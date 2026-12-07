"""Opt-in reminders per zone, with a fresh debt check before dispatch."""
from datetime import date, datetime, timedelta
from zoneinfo import ZoneInfo
import app as base
from customer_billing_overrides import effective

RD = ZoneInfo('America/Santo_Domingo')


def candidates(c, now):
    from zone_cut_scheduler import _zone_join
    rows = c.execute(f'''SELECT cu.id customer_id,cu.name,z.id zone_id,
        {effective('billing_day')} billing_day,{effective('cut_days_after')} cut_days_after,
        {effective('cut_time')} cut_time,z.whatsapp_reminder_days,
        {effective('whatsapp_reminder_start_time')} whatsapp_reminder_start_time,
        {effective('whatsapp_reminder_end_time')} whatsapp_reminder_end_time,
        {effective('suspend_invoice_count')} suspend_invoice_count,
        cu.override_whatsapp_reminder_start_time,cu.override_whatsapp_reminder_end_time,
        MIN(i.due_date) oldest_due,
        SUM(i.amount-COALESCE((SELECT SUM(p.amount) FROM payments p WHERE p.invoice_id=i.id),0)) balance
        FROM customers cu JOIN zones z ON {_zone_join()}
        JOIN invoices i ON i.customer_id=cu.id AND i.status='PENDIENTE'
        WHERE COALESCE(z.active,1)=1 AND {effective('whatsapp_reminder_enabled')}=1
        AND COALESCE(cu.status,'ACTIVO') NOT IN ('ELIMINADO','SUSPENDIDO')
        AND i.amount>COALESCE((SELECT SUM(p.amount) FROM payments p WHERE p.invoice_id=i.id),0)
        GROUP BY cu.id,z.id''').fetchall()
    for row in rows:
        try:
            due = now.date()
            stage = 'due'
            if int(row['billing_day'] or 30) == 30 and due.day in (3, 5):
                stage = 'followup' if due.day == 3 else 'warning'
                cutoff = due.replace(day=1).isoformat()
                predicate = 'i.due_date < ?'
            else:
                cutoff = due.isoformat()
                predicate = 'i.due_date = ?'
            if not c.execute(f"SELECT 1 FROM invoices i WHERE i.customer_id=? AND i.status='PENDIENTE' AND {predicate} AND i.amount>COALESCE((SELECT SUM(p.amount) FROM payments p WHERE p.invoice_id=i.id),0)", (row['customer_id'], cutoff)).fetchone():
                continue
            if c.execute("SELECT 1 FROM payment_promises WHERE customer_id=? AND status='PENDIENTE' AND promise_date>=?",(row['customer_id'],now.date().isoformat())).fetchone():
                continue
            cut_due = None
            if stage == 'warning':
                from zone_cut_scheduler import suspension_due_date
                threshold_due = suspension_due_date(c, row['customer_id'], int(row['suspend_invoice_count'] or 1), as_of=due)
                if threshold_due:
                    cut_due = threshold_due + timedelta(days=int(row['cut_days_after'] or 0))
            yield dict(row, stage=stage, cut_due=cut_due, due_date=due.isoformat(), event_key=f"ZONE_REMINDER:{row['customer_id']}:{row['zone_id']}:{due.isoformat()}")
        except (ValueError, TypeError):
            continue


def _in_window(row, now):
    if int(row['billing_day'] or 30) == 30 and row.get('override_whatsapp_reminder_start_time') is None and row.get('override_whatsapp_reminder_end_time') is None:
        start = {'due': '15:00', 'followup': '09:00', 'warning': '10:00'}[row['stage']]
        end = '20:00'
    else:
        start = str(row['whatsapp_reminder_start_time'] or '10:00')
        end = str(row['whatsapp_reminder_end_time'] or '20:00')
    current = now.strftime('%H:%M')
    return '08:00' <= start < end <= '20:00' and start <= current < end


def message_for(row):
    when = date.fromisoformat(row['due_date']).strftime('%d/%m/%Y')
    greeting = f"Hola {row['name']}, "
    closing = ' Gracias por preferir a Inter Flash.'
    if row['stage'] == 'followup':
        return greeting + 'te recordamos que tienes una factura pendiente de pago. Agradecemos realizar tu pago para mantener tu servicio activo.' + closing
    if row['stage'] == 'warning':
        tomorrow = row['cut_due'] == date.fromisoformat(row['due_date']) + timedelta(days=1)
        return greeting + 'tu factura continúa pendiente. Realiza tu pago a tiempo para evitar la suspensión de tu servicio' + (' mañana, día 6.' if tomorrow else '.') + closing
    return greeting + f"Inter Flash te recuerda que tienes RD${row['balance']:,.2f} pendientes. Tu factura vence hoy, {when}. Realiza tu pago para mantener tu servicio al día. Si ya pagaste, envíanos tu comprobante." + closing


def process(now=None):
    from whatsapp_events import enqueue
    now = now or datetime.now(RD).replace(tzinfo=None)
    if now.tzinfo is not None:
        now = now.astimezone(RD).replace(tzinfo=None)
    c = base.db()
    try:
        c.execute('BEGIN IMMEDIATE')
        count = 0
        for row in candidates(c, now):
            if not _in_window(row, now):
                continue
            message = message_for(row)
            count += int(enqueue(c,row['event_key'],row['customer_id'],'ZONE_REMINDER',message))
        c.commit()
        return count
    finally:
        c.close()


def valid(c, outbox_id, now=None):
    now = now or datetime.now(RD).replace(tzinfo=None)
    event = c.execute('SELECT event_key FROM whatsapp_event_keys WHERE outbox_id=?',(outbox_id,)).fetchone()
    if event:
        for row in candidates(c,now):
            if row['event_key'] == event[0].split('|PHONE:', 1)[0]:
                if not _in_window(row, now):
                    return None
                c.execute('UPDATE whatsapp_outbox SET message=? WHERE id=?',(message_for(row),outbox_id))
                return True
    return False
