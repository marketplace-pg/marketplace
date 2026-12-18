# Security and launch checklist

## Before any public deployment
- Replace development secret and admin password with strong random secrets stored outside source code.
- Restrict CORS to the actual BOXION web/mobile origins.
- Enforce HTTPS and secure cookie/token storage.
- Add rate limiting, login throttling, email/phone verification and account recovery.
- Add role-based access controls and ownership checks to every object endpoint.
- Add CSRF protection if cookie authentication is introduced.
- Validate and sanitise all user input; add upload scanning and file type/size limits before enabling uploads.
- Add audit logs for admin actions, moderation, verification, order status and disputes.
- Add privacy notice, retention schedule, consent and data-subject request processes.
- Back up database and test restoration.
- Add monitoring, alerting, incident response and disaster recovery.
- Conduct independent application security testing and penetration testing.
- Review PNG legal obligations, IPA registration, IRC tax, consumer protection, data/privacy, sector licensing and payment rules with qualified advisers.
- Do not claim seller verification unless checked against an authoritative source and evidence retained under a lawful process.

## Payment and delivery
This kit records order totals and payment status but does not process money. Integrate only an approved provider using its official API, signed webhooks, idempotency, reconciliation and refund/dispute procedures.
Delivery status is manual in this starter kit. Carrier APIs require partner contracts, credentials and service-level agreements.
