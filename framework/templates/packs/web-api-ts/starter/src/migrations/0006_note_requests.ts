// Một khoá cho một lần tạo. Ghi chú của starter bất biến, không sao chép nội dung.
import { type Kysely, sql } from "kysely";

export async function up(db: Kysely<unknown>): Promise<void> {
  await sql`
    SET LOCAL lock_timeout = '5s';
    SET LOCAL statement_timeout = '60s';
    CREATE TABLE note_requests (
      tenant_id uuid NOT NULL DEFAULT app.current_tenant() REFERENCES tenants(id),
      user_id uuid NOT NULL REFERENCES users(id),
      request_id uuid NOT NULL,
      note_id uuid NOT NULL REFERENCES notes(id) ON DELETE CASCADE,
      PRIMARY KEY (tenant_id, user_id, request_id)
    );
    ALTER TABLE note_requests ENABLE ROW LEVEL SECURITY;
    ALTER TABLE note_requests FORCE ROW LEVEL SECURITY;
    CREATE POLICY note_requests_tenant ON note_requests
      USING (tenant_id = app.current_tenant())
      WITH CHECK (tenant_id = app.current_tenant());
    GRANT SELECT, INSERT ON note_requests TO app_rw;
  `.execute(db);
}

export async function down(db: Kysely<unknown>): Promise<void> {
  await sql`
    SET LOCAL lock_timeout = '5s';
    SET LOCAL statement_timeout = '60s';
    DROP TABLE note_requests;
  `.execute(db);
}
