# Deploying on AWS Free Tier (EC2 + Amplify + GitHub Actions)

Goal: the app live on the internet for ~$0 while the free tier lasts, and
billing that stops when the EC2 instance is stopped. No load balancer, no
NAT gateway, no RDS, no Elastic IP — those are the quiet money leaks.

Architecture:

```
GitHub (main) ──push──> GitHub Actions ──tests──> build image ──> GHCR (free)
                                                        │
Frontend (React) ──Amplify auto-deploy──> https://…amplifyapp.com
Backend  (Django) ──SSH deploy─────────> EC2 t3.micro :8000 (Docker)
Photos   ──────────────────────────────> S3 bucket (media/)
Database ──────────────────────────────> Supabase PostgreSQL (unchanged)
```

## 0. Before you start — rotate the leaked credentials

A `.env` file is committed in this public repo's history (see
`PROJECT_PLAN.md`). Before anything is public on AWS:

1. In Supabase: reset the database password, and rotate any API keys.
2. Update your local `.env` with the new values.
3. Untrack the file: `git rm --cached .env` and commit that (history
   still holds the old values — rotation is what actually protects you).

## 1. S3 bucket for photos (5 min)

Photos of known people must live in S3 — the disk on EC2 is wiped on
every redeploy. S3 free tier is 5 GB; these photos are tiny.

1. AWS Console → S3 → Create bucket. Name: something unguessable, e.g.
   `alzheimer-photos-<random>`. Region: **ap-south-1** (Mumbai).
   Leave "Block all public access" ON for now — step 3 opens just
   `media/*` for reading.
2. IAM → Users → Create user `alzheimer-app` (no console access).
   Attach an inline policy (replace `BUCKET`):
   ```json
   {
     "Version": "2012-10-17",
     "Statement": [{
       "Effect": "Allow",
       "Action": ["s3:PutObject", "s3:GetObject", "s3:DeleteObject"],
       "Resource": "arn:aws:s3:::BUCKET/media/*"
     }]
   }
   ```
   Create an access key for the user; save the key id + secret — they go
   in the server `.env` as `AWS_ACCESS_KEY_ID` /
   `AWS_SECRET_ACCESS_KEY`, never in git.
3. S3 → your bucket → Permissions → Bucket policy (replace `BUCKET`) so
   photos can be viewed by URL, then turn OFF only the "Block public
   access to buckets and objects granted through new public bucket
   policies" setting:
   ```json
   {
     "Version": "2012-10-17",
     "Statement": [{
       "Sid": "PublicReadMedia",
       "Effect": "Allow",
       "Principal": "*",
       "Action": "s3:GetObject",
       "Resource": "arn:aws:s3:::BUCKET/media/*"
     }]
   }
   ```
   Trade-off, stated plainly: anyone with a photo URL can view that
   photo. For a college demo this is the pragmatic choice; the bucket
   name is unguessable and nothing else in it is public.

## 2. EC2 instance (10 min)

1. AWS Console → EC2 → Launch instance.
   - Name: `alzheimer-api`
   - AMI: **Ubuntu Server 24.04 LTS**
   - Instance type: **t3.micro** (free tier)
   - Key pair: create one, download the `.pem` (you need it for SSH and
     for the GitHub secret later).
   - Network: create/use a security group with **SSH (22) from My IP**
     and **Custom TCP 8000 from 0.0.0.0/0** (the Amplify frontend calls
     it; its IPs change, so the port stays open — acceptable for a demo).
   - Storage: **8 GB gp3** (inside the 30 GB free tier).
2. SSH in and install Docker:
   ```bash
   ssh -i your-key.pem ubuntu@<ec2-public-dns>
   sudo apt-get update && sudo apt-get install -y docker.io docker-compose-v2
   sudo usermod -aG docker ubuntu
   # log out and back in so the group applies
   ```
3. Clone the repo and create the server `.env`:
   ```bash
   git clone https://github.com/Yui096/alzheimer-assistant.git
   cd alzheimer-assistant
   cp .env.example .env
   nano .env
   ```
   Fill in (real values, never committed):
   ```
   DATABASE_URL=postgres://postgres:<new-password>@db.<ref>.supabase.co:5432/postgres
   GROQ_API_KEY=gsk_...
   SECRET_KEY=<a long random string — generate one, don't reuse the dev key>
   DEBUG=False
   ALLOWED_HOSTS=<ec2-public-dns>,localhost,127.0.0.1
   CORS_ALLOWED_ORIGINS=https://<your-app>.amplifyapp.com
   CSRF_TRUSTED_ORIGINS=http://<ec2-public-dns>:8000
   AWS_STORAGE_BUCKET_NAME=<your bucket>
   AWS_S3_REGION_NAME=ap-south-1
   AWS_ACCESS_KEY_ID=...
   AWS_SECRET_ACCESS_KEY=...
   ```
   Start it:
   ```bash
   docker compose up -d
   curl http://localhost:8000/     # expect {"status": "ok", ...}
   docker compose logs -f          # Ctrl+C to exit the log view
   ```

## 3. GitHub Actions pipeline (5 min)

Repo → Settings → Secrets and variables → Actions → New repository secret:

| Secret | Value |
|---|---|
| `EC2_HOST` | the EC2 public DNS, e.g. `ec2-…ap-south-1.compute.amazonaws.com` |
| `EC2_USER` | `ubuntu` |
| `EC2_SSH_KEY` | the full contents of the `.pem` file |

From then on, every push to `main` runs the tests, builds the image on
the GitHub runner (the dlib compile needs its RAM — the micro could not
do it), pushes it to GHCR, and SSH-deploys it to the EC2. The first
pipeline run takes ~15–25 minutes, mostly the dlib compile; later runs
reuse Docker layer caching.

## 4. Frontend on Amplify (10 min)

1. AWS Console → Amplify → New app → Host web app → GitHub → pick this
   repo, branch `main`.
2. App settings: set the **frontend root directory** to `frontend`.
   Build settings (Amplify usually detects Vite):
   - Build command: `npm run build`
   - Output directory: `dist`
3. Environment variables → add:
   `VITE_API_URL` = `http://<ec2-public-dns>:8000`
4. Deploy. You get a `https://….amplifyapp.com` URL — put that exact URL
   in the server `.env` as `CORS_ALLOWED_ORIGINS`, then
   `docker compose up -d` again on the EC2 so the API accepts it.

## 5. Verify end to end

1. Open the Amplify URL → register a caretaker → create a patient →
   log in as the patient → ask a question (needs a memory added first).
2. Add a known person with a photo → check the photo loads (its URL
   should start with `https://<bucket>.s3…`).
3. "Who Is This?" with that photo.

## 6. Stopping (and restarting) — the money switch

- **Stop:** EC2 Console → select the instance → Instance state →
  **Stop instance**. Compute billing stops immediately. Amplify, S3 and
  Supabase are usage-based and sit at ~$0 for demo traffic.
- **Start:** Instance state → **Start instance**. Note the **public DNS
  changes** on restart — update `VITE_API_URL` in Amplify (it redeploys
  in ~2 min) and `ALLOWED_HOSTS` / `CSRF_TRUSTED_ORIGINS` in the server
  `.env`, then `docker compose up -d`.
- Tip: the free tier gives 750 EC2 hours a month, so leaving it running
  through demo week costs $0 too.

## Costs (while free tier lasts)

| Piece | Running | Stopped |
|---|---|---|
| EC2 t3.micro | $0 | $0 |
| EBS 8 GB | $0 | $0 |
| Amplify / S3 / GHCR | ~$0 | ~$0 |
| **Total** | **$0** | **$0** |

After the 12-month free tier: ~$8–10/month running, ~$1/month stopped
(just the disk). No bill surprises: there is no load balancer, NAT
gateway, RDS or Elastic IP in this setup.

## Optional later (not needed for the demo)

- HTTPS for the API: add a Caddy container + a free subdomain
  (e.g. DuckDNS) for automatic Let's Encrypt. The demo works over HTTP.
- A custom domain for the Amplify app (Route 53: $0.50/month/zone).
