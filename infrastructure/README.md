# Local infrastructure security and service identities

Compose is for local development. Its PostgreSQL, RabbitMQ, and Silo ports
bind to `127.0.0.1`; services on the Compose network continue to use service
names. Copy `.env.example` to `.env` and replace every `replace_with_*` value
with a unique generated secret. Never overwrite an existing `.env` or commit
it. Docker users with access to container inspection can read credentials
provided through environment variables.

The Compose RabbitMQ account is for local broker administration only. Create a
separate publisher identity in the `/` virtual host for the AI Assistant.
Because the publisher declares `datamind.events` on each publish, it needs
`configure` and `write` permissions limited to that exchange (for example,
`^datamind\.events$` for both); it does not need `read` permission. Do not use
the default administrator identity in `RABBITMQ_URL`. The publisher declares a
durable topic exchange, sends persistent messages, enables publisher confirms,
and uses mandatory routing. The ETL Service declares a durable queue bound to
`dataset.prepared`, with a TTL retry queue and durable dead-letter queue. Give
its separate runtime identity configure/read permissions for its queues and
exchange, consume permission on the main queue, and write permission for the
retry queue. Configure `ETL_RABBITMQ_URL` in `.env`; do not reuse the broker
administrator or AI publisher identity.

The optional `ai-assistantservice/scripts/test_rabbitmq.py` diagnostic creates
and binds a temporary queue, so it needs a separate short-lived diagnostic
identity with queue configure/read permissions. Do not grant those permissions
to the runtime publisher identity just to run the diagnostic; remove the
temporary identity after the check.

The Compose Silo root account is for local administration only. Create the
private `datamind-datasets` bucket out of band and create a dedicated AI
application identity with access limited to object writes and cleanup deletes
under:

- `arn:aws:s3:::datamind-datasets/original/*`
- `arn:aws:s3:::datamind-datasets/prepared/*`

The identity does not need bucket creation, bucket listing, or object reads.
For S3-compatible policy engines, allow only `s3:PutObject`,
`s3:AbortMultipartUpload`, and `s3:DeleteObject` on those object resources;
deny anonymous access and do not attach a bucket-administration policy. Confirm
that the deployed Silo version supports these policy actions and resource
patterns before applying them. The application does not create, delete, or
check buckets during uploads. Configure `S3_ENDPOINT`, `S3_BUCKET`,
`S3_ACCESS_KEY`, `S3_SECRET_KEY`, `S3_SECURE`, and the connect/read timeout
settings in the AI Assistant's own runtime environment.

Create a separate ETL MinIO identity. It needs reads under `prepared/*`,
writes under `bronze/*`, `silver/*`, `quarantine/*`, `gold/*`, and `etl/*`, and
the bucket-level permission used by ETL readiness checks. Configure
`ETL_MINIO_ACCESS_KEY` and `ETL_MINIO_SECRET_KEY`; never use the Silo root
identity. The ETL worker stores the raw prepared bytes in Bronze and registers
the Gold object with BI only after its upload succeeds. Configure
`ETL_AI_SERVICE_BASE_URL` to reach the AI Assistant from the ETL container; ETL
uses the AI service's authenticated ownership check before returning an
execution manifest. `ETL_CORS_ORIGINS` is a comma-separated allowlist of
explicit frontend origins.

Production deployments must use TLS for PostgreSQL, AMQPS for RabbitMQ, HTTPS
for Auth Service, and TLS for Silo. Store runtime credentials in the
deployment's secret manager or supported file-secret mechanism, not in source
control or image build arguments. Do not pass PostgreSQL bootstrap or migration
credentials to API containers. Review `postgres/README.md` and the role
provisioning template before manually provisioning database identities.

## Consistency limits

Dataset upload writes original and prepared objects before publishing
`dataset.prepared`. If the second object upload fails, the route attempts to
remove only the deterministic keys generated for that dataset UUID, including
an upload call that may have succeeded remotely before timing out. If
publishing or the final database commit fails, it retains the objects because
the broker may have accepted the event before a timeout or connection loss.
There is no transactional outbox or reconciliation worker. The ETL consumer
uses deterministic stage keys and a MinIO completion manifest keyed by
`dataset_id`; it acknowledges only after processing and BI registration. A
crash after BI registration can repeat registration, which updates the BI
registry entry keyed by dataset ID. This is at-least-once delivery, not
exactly-once processing; do not infer ETL completion from the prepared event.

Publisher confirms indicate broker acceptance, not consumer processing. A
durable exchange and persistent message are not sufficient to guarantee
consumption unless a durable queue is bound and the consumer acknowledges
messages. The mandatory flag makes an unroutable publication fail visibly, but
does not provide replay or exactly-once processing.
