"""Nullable per-customer settings; NULL always inherits the assigned zone."""
from datetime import datetime

FIELDS = {
    'billing_day': ('INTEGER', 'Día de vencimiento', 1, 31),
    'invoice_days_before': ('INTEGER', 'Facturar días antes', 0, 31),
    'cut_days_after': ('INTEGER', 'Corte días después del vencimiento', 0, 31),
    'cut_time': ('TEXT', 'Hora de corte', None, None),
    'suspend_invoice_count': ('INTEGER', 'Facturas vencidas para cortar', 1, 12),
    'whatsapp_reminder_enabled': ('INTEGER', 'Avisos WhatsApp (0=no, 1=sí)', 0, 1),
    'whatsapp_reminder_start_time': ('TEXT', 'Inicio de avisos', None, None),
    'whatsapp_reminder_end_time': ('TEXT', 'Fin de avisos', None, None),
}


def ensure_schema(c):
    columns = {r['name'] for r in c.execute('PRAGMA table_info(customers)')}
    for field, (kind, *_rest) in FIELDS.items():
        name = 'override_' + field
        if name not in columns:
            c.execute(f'ALTER TABLE customers ADD COLUMN {name} {kind}')


def effective(field, zone_expression=None):
    if field not in FIELDS:
        raise ValueError('Configuración desconocida')
    return f'COALESCE(cu.override_{field},{zone_expression or "z." + field})'


def display_time(value):
    if not value:
        return ''
    try:
        return datetime.strptime(parse_time(value), '%H:%M').strftime('%I:%M %p').lstrip('0')
    except ValueError:
        return value


def parse_time(value):
    for fmt in ('%I:%M %p', '%H:%M'):
        try:
            return datetime.strptime(value.upper(), fmt).strftime('%H:%M')
        except ValueError:
            continue
    raise ValueError('Hora inválida')


def parse(form, zone):
    values = {}
    for field, (kind, label, low, high) in FIELDS.items():
        raw = (form.get(field) or '').strip()
        if not raw:
            values[field] = None
            continue
        try:
            if kind == 'INTEGER':
                value = int(raw)
                if not low <= value <= high:
                    raise ValueError()
            else:
                value = parse_time(raw)
            values[field] = value
        except ValueError:
            raise ValueError('Valor inválido: ' + label) from None
    start = values['whatsapp_reminder_start_time'] or zone['whatsapp_reminder_start_time']
    end = values['whatsapp_reminder_end_time'] or zone['whatsapp_reminder_end_time']
    if not '08:00' <= start < end <= '20:00':
        raise ValueError('El horario de avisos debe estar entre 8:00 AM y 8:00 PM.')
    return values
