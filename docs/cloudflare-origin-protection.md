# Cloudflare origin protection

Production traffic for `cer-ai.com` and `www.cer-ai.com` is proxied through
Cloudflare. A request-header transform **sets** `X-CERAI-Origin-Secret` to a
cryptographically random secret, replacing any client-supplied value. Store the
same value only in Railway's `CERAI_ORIGIN_SECRET` variable, never in Git.
`CERAI_REQUIRE_CLOUDFLARE=1` enables the outermost application middleware.

The guard rejects missing, wrong and duplicate credentials before authentication,
page rendering, uploads, reports or analysis. Host, CF-Ray and CF-Connecting-IP
alone do not grant access. The credential is removed before route processing.
Only exact GET/HEAD `/health` remains public for Railway, returning a constant
liveness response. WebSocket connections also require the origin credential.
This is application-layer origin authentication; Railway still receives and
rejects direct network requests.

## Rollout

1. Enable the Cloudflare header transform for both public hostnames.
2. Set the matching Railway variables with deployment skipped.
3. Run tests and push the code. The existing CI gate must pass before Railway
   switches production to the new deployment.
4. Verify public homepage, login page and clinical authentication behavior over
   both hostnames. Verify direct Railway requests return 403, including forged
   Cloudflare headers, while `/health` remains 200.

Local development and tests keep enforcement off unless explicitly configured.
If rollback is required, restore the previous application deployment and matching
configuration; do not remove the Cloudflare header while enforcement is enabled.

## Login rate limit

Cloudflare rule `CER-AI login burst protection` matches only POST `/auth/login`
and `/auth/login/`. The threshold is **5 requests per IP per 10 seconds** with
a **10-second block**. A clinic's shared public IP shares this allowance.
Analysis, image uploads, reports and job polling are outside this rate limit.
The existing account-based failed-password limit remains independently enforced.
