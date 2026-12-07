import os
import tempfile
import unittest
from datetime import date, datetime
from unittest.mock import patch

_tmp = tempfile.TemporaryDirectory()
os.environ['DB_PATH'] = _tmp.name + '/billing.db'
os.environ['INTERFLASH_TESTING'] = '1'
with patch('threading.Thread.start'):
    import wsgi
import app as base
import zone_cut_scheduler as cuts
import zone_whatsapp_reminders as reminders


class CustomerBillingTests(unittest.TestCase):
    def setUp(self):
        c = base.db()
        for table in ('payments', 'invoices', 'customers', 'zones', 'router_commands', 'payment_promises'):
            c.execute('DELETE FROM ' + table)
        c.execute("INSERT INTO zones(id,name,billing_day,invoice_days_before,cut_days_after,cut_time,whatsapp_reminder_enabled) VALUES(1,'Prueba',30,0,6,'14:00',1)")
        for cid in (1, 2):
            c.execute("INSERT INTO customers(id,name,pppoe,zone_id,plan_id,status,invoice_generation_enabled) VALUES(?,? ,?,1,1,'ACTIVO',1)", (cid, str(cid), str(cid)))
        c.execute("UPDATE customers SET override_billing_day=15,override_cut_days_after=2,override_cut_time='12:00' WHERE id=1")
        c.execute("UPDATE app_settings SET value='0' WHERE key='auto_suspend'")
        c.commit(); c.close()

    def test_invoice_and_cut_isolation(self):
        class Clock(date):
            @classmethod
            def today(cls): return cls(2026, 10, 30)
        with patch.object(cuts, 'date', Clock):
            self.assertEqual(cuts.run_billing()[0], 2)
        c = base.db()
        self.assertEqual([tuple(r) for r in c.execute('SELECT customer_id,due_date FROM invoices ORDER BY customer_id')], [(1,'2026-10-15'),(2,'2026-10-30')])
        c.close()
        self.assertEqual(cuts.process_zone_cuts(datetime(2026,10,17,11,59), dry_run=True), [])
        self.assertEqual([r['customer_id'] for r in cuts.process_zone_cuts(datetime(2026,10,17,12), dry_run=True)], [1])
        self.assertEqual([r['customer_id'] for r in cuts.process_zone_cuts(datetime(2026,11,5,14), dry_run=True)], [1,2])

    def test_reminders_and_reset(self):
        c = base.db()
        for cid, due in ((1,'2026-10-15'),(2,'2026-10-30')):
            c.execute("INSERT INTO invoices(customer_id,concept,amount,issue_date,due_date,status) VALUES(?,'Internet',1000,'2026-10-01',?,'PENDIENTE')", (cid,due))
        self.assertEqual([r['customer_id'] for r in reminders.candidates(c,datetime(2026,10,15,15))], [1])
        self.assertEqual([r['customer_id'] for r in reminders.candidates(c,datetime(2026,11,3,9))], [2])
        c.execute('UPDATE customers SET override_billing_day=NULL,override_cut_days_after=NULL,override_cut_time=NULL WHERE id=1')
        c.commit(); c.close()
        self.assertEqual(cuts.process_zone_cuts(datetime(2026,10,17,12), dry_run=True), [])

    def test_admin_form_can_save_and_reset(self):
        client = wsgi.app.test_client()
        with client.session_transaction() as session:
            session['auth'] = True
            session['role'] = 'ADMIN'
        path = '/customers/1/billing-settings'
        self.assertEqual(client.get(path).status_code, 200)
        self.assertIn('Facturación individual'.encode(), client.get('/customers/1/edit').data)
        self.assertIn(b'2:00 PM', client.get(path).data)
        self.assertIn(b'Editar cliente', client.get(path).data)
        with client.session_transaction() as session:
            csrf = session['customer_billing_csrf']
        self.assertEqual(client.post(path, data={'billing_day':'8'}).status_code, 400)
        self.assertEqual(client.post(path, data={'csrf':csrf,'billing_day':'8','cut_days_after':'0','cut_time':'2:30 PM'}).status_code, 302)
        c = base.db()
        self.assertEqual(tuple(c.execute('SELECT override_billing_day,override_cut_days_after FROM customers WHERE id=1').fetchone()), (8,0))
        self.assertEqual(c.execute('SELECT override_cut_time FROM customers WHERE id=1').fetchone()[0], '14:30')
        self.assertIsNone(c.execute('SELECT override_billing_day FROM customers WHERE id=2').fetchone()[0])
        c.close()
        self.assertEqual(client.post(path, data={'csrf':csrf}).status_code, 302)
        c = base.db()
        self.assertIsNone(c.execute('SELECT override_billing_day FROM customers WHERE id=1').fetchone()[0]); c.close()
