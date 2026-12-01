import os
import sys
import unittest
import app as main_app

TEST_DB = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'test_solar.db')

class SolarInventoryE2ETest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        main_app.DATABASE = TEST_DB
        if os.path.exists(TEST_DB):
            try:
                os.remove(TEST_DB)
            except Exception:
                pass
        main_app.init_db()
        cls.client = main_app.app.test_client()

    @classmethod
    def tearDownClass(cls):
        if os.path.exists(TEST_DB):
            try:
                os.remove(TEST_DB)
            except Exception:
                pass

    def test_01_index_html_renders(self):
        res = self.client.get('/')
        self.assertEqual(res.status_code, 200)
        html = res.data.decode('utf-8')
        self.assertIn('SOLAR INVENTORY', html)
        self.assertIn('Item Master', html)
        self.assertIn('Party Master', html)
        self.assertIn('Purchase', html)

    def test_02_dashboard_stats(self):
        res = self.client.get('/api/dashboard/stats')
        self.assertEqual(res.status_code, 200)
        stats = res.get_json()
        self.assertGreaterEqual(stats['total_purchases'], 1)
        self.assertGreaterEqual(stats['total_suppliers'], 1)
        self.assertGreaterEqual(stats['total_items'], 3)

    def test_03_scenario_dcr_panel_500_serials(self):
        # 1. Fetch supplier and Tata 540W DCR Panel
        p_res = self.client.get('/api/parties?type=Supplier')
        supplier_id = p_res.get_json()[0]['id']

        i_res = self.client.get('/api/items')
        tata_panel = next(i for i in i_res.get_json() if i['item_name'] == 'Tata 540W DCR Panel')
        self.assertEqual(tata_panel['dcr'], 'Yes')
        self.assertEqual(tata_panel['serial_required'], 1)

        # 2. Test 498 serials when 500 required -> Should FAIL
        serials_498 = [f"TATA-500-LOT-{i:05d}" for i in range(1, 499)]
        res_fail = self.client.post('/api/purchases', json={
            'supplier_id': supplier_id,
            'purchase_date': '2026-09-30',
            'invoice_number': 'INV-LOT-500',
            'do_number': 'DO-LOT-500',
            'items': [{
                'item_id': tata_panel['id'],
                'quantity': 500,
                'serial_numbers': serials_498
            }]
        })
        self.assertEqual(res_fail.status_code, 400)
        self.assertEqual(res_fail.get_json()['error'], "500 serial numbers are required. Only 498 entered.")

        # 3. Enter exactly 500 serials -> Should SUCCEED
        serials_500 = [f"TATA-500-LOT-{i:05d}" for i in range(1, 501)]
        res_success = self.client.post('/api/purchases', json={
            'supplier_id': supplier_id,
            'purchase_date': '2026-09-30',
            'invoice_number': 'INV-LOT-500',
            'do_number': 'DO-LOT-500',
            'description': 'Bulk 500 DCR Panels Order',
            'items': [{
                'item_id': tata_panel['id'],
                'quantity': 500,
                'serial_numbers': serials_500
            }]
        })
        self.assertEqual(res_success.status_code, 200)
        pur_id = res_success.get_json()['purchase_id']

        # Verify details
        det_res = self.client.get(f'/api/purchases/{pur_id}')
        det = det_res.get_json()
        self.assertEqual(det['total_quantity'], 500)
        self.assertEqual(det['items'][0]['serial_count'], 500)

        # Verify searching serials
        search_res = self.client.get(f'/api/purchases/{pur_id}/items/{tata_panel["id"]}/serials?q=00250')
        self.assertEqual(search_res.status_code, 200)
        matched = search_res.get_json()
        self.assertEqual(len(matched), 1)
        self.assertEqual(matched[0]['serial_number'], 'TATA-500-LOT-00250')

    def test_04_scenario_non_dcr_panel_200_no_serials(self):
        p_res = self.client.get('/api/parties?type=Supplier')
        supplier_id = p_res.get_json()[0]['id']

        i_res = self.client.get('/api/items')
        nondcr_panel = next(i for i in i_res.get_json() if i['item_name'] == '550W Non-DCR Panel')
        self.assertEqual(nondcr_panel['dcr'], 'No')
        self.assertEqual(nondcr_panel['serial_required'], 0)

        # Non-DCR Panel: 200 Qty, no serials
        res = self.client.post('/api/purchases', json={
            'supplier_id': supplier_id,
            'purchase_date': '2026-09-30',
            'invoice_number': 'INV-NON-DCR-200',
            'do_number': 'DO-200',
            'items': [{
                'item_id': nondcr_panel['id'],
                'quantity': 200,
                'serial_numbers': []
            }]
        })
        self.assertEqual(res.status_code, 200)
        pur_id = res.get_json()['purchase_id']

        det = self.client.get(f'/api/purchases/{pur_id}').get_json()
        self.assertEqual(det['total_quantity'], 200)
        self.assertEqual(det['items'][0]['serial_count'], 0)

    def test_05_scenario_inverter_20_serials(self):
        p_res = self.client.get('/api/parties?type=Supplier')
        supplier_id = p_res.get_json()[0]['id']

        i_res = self.client.get('/api/items')
        inverter = next(i for i in i_res.get_json() if i['item_name'] == '10KW Inverter')
        self.assertEqual(inverter['dcr'], 'Not Applicable')
        self.assertEqual(inverter['serial_required'], 1)

        inv_serials = [f"INV-10K-{i:03d}" for i in range(1, 21)]
        res = self.client.post('/api/purchases', json={
            'supplier_id': supplier_id,
            'purchase_date': '2026-09-30',
            'invoice_number': 'INV-INV-020',
            'do_number': 'DO-INV-020',
            'items': [{
                'item_id': inverter['id'],
                'quantity': 20,
                'serial_numbers': "\n".join(inv_serials)
            }]
        })
        self.assertEqual(res.status_code, 200)
        pur_id = res.get_json()['purchase_id']

        det = self.client.get(f'/api/purchases/{pur_id}').get_json()
        self.assertEqual(det['total_quantity'], 20)
        self.assertEqual(det['items'][0]['serial_count'], 20)

    def test_06_delete_protection_for_used_items_and_parties(self):
        i_res = self.client.get('/api/items')
        tata_panel = next(i for i in i_res.get_json() if i['item_name'] == 'Tata 540W DCR Panel')
        
        # Deleting tata_panel should be blocked
        del_item_res = self.client.delete(f'/api/items/{tata_panel["id"]}')
        self.assertEqual(del_item_res.status_code, 400)
        self.assertIn('referenced in', del_item_res.get_json()['error'])

        # Deleting supplier should be blocked
        p_res = self.client.get('/api/parties?type=Supplier')
        supplier_id = p_res.get_json()[0]['id']
        del_party_res = self.client.delete(f'/api/parties/{supplier_id}')
        self.assertEqual(del_party_res.status_code, 400)
        self.assertIn('linked to', del_party_res.get_json()['error'])

    def test_07_bulk_serial_check_api(self):
        # TATA-500-LOT-00001 was saved in test_03
        res = self.client.post('/api/check_serials', json={
            'serials': ['TATA-500-LOT-00001', 'BRAND-NEW-SERIAL-999']
        })
        self.assertEqual(res.status_code, 200)
        existing = res.get_json()['existing']
        self.assertIn('TATA-500-LOT-00001', existing)
        self.assertNotIn('BRAND-NEW-SERIAL-999', existing)

if __name__ == '__main__':
    unittest.main()
