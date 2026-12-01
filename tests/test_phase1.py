import os
import sys
import json
import unittest
import app as main_app

TEST_DB = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'test_solar.db')

class SolarInventoryPhase1Test(unittest.TestCase):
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

    def test_01_seed_data(self):
        res = self.client.get('/api/items')
        self.assertEqual(res.status_code, 200)
        items = res.get_json()
        names = [i['item_name'] for i in items]
        self.assertIn('Tata 540W DCR Panel', names)
        self.assertIn('550W Non-DCR Panel', names)
        self.assertIn('10KW Inverter', names)

        res = self.client.get('/api/parties')
        self.assertEqual(res.status_code, 200)
        parties = res.get_json()
        pnames = [p['party_name'] for p in parties]
        self.assertIn('ABC Solar', pnames)
        self.assertIn('MM Enterprises', pnames)

    def test_02_item_master_crud(self):
        # Create new item
        new_item = {
            'item_name': 'Adani 545W DCR Panel',
            'item_type': 'Panel',
            'watt_capacity': '545W',
            'dcr': 'Yes',
            'serial_required': 1,
            'status': 'Active'
        }
        res = self.client.post('/api/items', json=new_item)
        self.assertEqual(res.status_code, 200)
        item_id = res.get_json()['id']

        # Duplicate item name check
        res = self.client.post('/api/items', json=new_item)
        self.assertEqual(res.status_code, 400)
        self.assertIn('already exists', res.get_json()['error'])

        # Update item
        res = self.client.put(f'/api/items/{item_id}', json={
            'item_name': 'Adani 545W DCR Bi-facial Panel',
            'item_type': 'Panel',
            'watt_capacity': '545W',
            'dcr': 'Yes',
            'serial_required': 1,
            'status': 'Active'
        })
        self.assertEqual(res.status_code, 200)

        # Delete unused item
        res = self.client.delete(f'/api/items/{item_id}')
        self.assertEqual(res.status_code, 200)

    def test_03_party_master_crud(self):
        new_party = {
            'party_name': 'Vikram Solar Supplier',
            'party_type': 'Supplier',
            'mobile': '9900112233',
            'gst_number': '19AAAAA0000A1Z5',
            'address': 'Kolkata, West Bengal',
            'status': 'Active'
        }
        res = self.client.post('/api/parties', json=new_party)
        self.assertEqual(res.status_code, 200)
        pid = res.get_json()['id']

        # Update party
        res = self.client.put(f'/api/parties/{pid}', json={
            'party_name': 'Vikram Solar Limited',
            'party_type': 'Supplier',
            'mobile': '9900112244',
            'gst_number': '19AAAAA0000A1Z5',
            'address': 'Kolkata, WB',
            'status': 'Active'
        })
        self.assertEqual(res.status_code, 200)

        # Delete party
        res = self.client.delete(f'/api/parties/{pid}')
        self.assertEqual(res.status_code, 200)

    def test_04_purchase_dcr_validation_mismatch(self):
        # Fetch Supplier ID and Tata 540W DCR Panel ID
        p_res = self.client.get('/api/parties?type=Supplier')
        supplier_id = p_res.get_json()[0]['id']

        i_res = self.client.get('/api/items')
        tata_panel = next(i for i in i_res.get_json() if i['item_name'] == 'Tata 540W DCR Panel')

        # Test case from prompt:
        # If Quantity = 500, exactly 500 serial numbers must be entered.
        # If only 498 are entered, do not allow saving and show:
        # "500 serial numbers are required. Only 498 entered."
        serials_498 = [f"TEST-TATA-{i:04d}" for i in range(1, 499)] # 498 items
        payload = {
            'supplier_id': supplier_id,
            'purchase_date': '2026-09-30',
            'invoice_number': 'INV-TEST-498',
            'do_number': 'DO-498',
            'items': [
                {
                    'item_id': tata_panel['id'],
                    'quantity': 500,
                    'serial_numbers': serials_498
                }
            ]
        }
        res = self.client.post('/api/purchases', json=payload)
        self.assertEqual(res.status_code, 400)
        error_msg = res.get_json()['error']
        self.assertEqual(error_msg, "500 serial numbers are required. Only 498 entered.")

    def test_05_purchase_dcr_validation_duplicate_within_entry(self):
        p_res = self.client.get('/api/parties?type=Supplier')
        supplier_id = p_res.get_json()[0]['id']

        i_res = self.client.get('/api/items')
        tata_panel = next(i for i in i_res.get_json() if i['item_name'] == 'Tata 540W DCR Panel')

        # Enter 3 serial numbers for quantity 3, but with duplicates
        payload = {
            'supplier_id': supplier_id,
            'purchase_date': '2026-09-30',
            'invoice_number': 'INV-DUP-ENTRY',
            'do_number': 'DO-DUP',
            'items': [
                {
                    'item_id': tata_panel['id'],
                    'quantity': 3,
                    'serial_numbers': ['TATA-DUP-01', 'TATA-DUP-02', 'TATA-DUP-01']
                }
            ]
        }
        res = self.client.post('/api/purchases', json=payload)
        self.assertEqual(res.status_code, 400)
        self.assertIn('Duplicate serial number', res.get_json()['error'])

    def test_06_purchase_dcr_validation_duplicate_in_db(self):
        p_res = self.client.get('/api/parties?type=Supplier')
        supplier_id = p_res.get_json()[0]['id']

        i_res = self.client.get('/api/items')
        tata_panel = next(i for i in i_res.get_json() if i['item_name'] == 'Tata 540W DCR Panel')

        # 'TATA001' was already seeded in database
        payload = {
            'supplier_id': supplier_id,
            'purchase_date': '2026-09-30',
            'invoice_number': 'INV-DB-DUP',
            'do_number': 'DO-DB-DUP',
            'items': [
                {
                    'item_id': tata_panel['id'],
                    'quantity': 1,
                    'serial_numbers': ['TATA001']
                }
            ]
        }
        res = self.client.post('/api/purchases', json=payload)
        self.assertEqual(res.status_code, 400)
        self.assertIn("already exists in the database", res.get_json()['error'])

    def test_07_purchase_nondcr_no_serial_and_multi_item(self):
        p_res = self.client.get('/api/parties?type=Supplier')
        supplier_id = p_res.get_json()[0]['id']

        i_res = self.client.get('/api/items')
        nondcr_panel = next(i for i in i_res.get_json() if i['item_name'] == '550W Non-DCR Panel')
        inv_item = next(i for i in i_res.get_json() if i['item_name'] == '10KW Inverter')

        # Non-DCR Panel: Qty 200, no serials needed
        # Inverter: Qty 2, 2 serials
        payload = {
            'supplier_id': supplier_id,
            'purchase_date': '2026-09-30',
            'invoice_number': 'INV-MULTI-01',
            'do_number': 'DO-MULTI-01',
            'description': 'Regular supply',
            'items': [
                {
                    'item_id': nondcr_panel['id'],
                    'quantity': 200,
                    'serial_numbers': []
                },
                {
                    'item_id': inv_item['id'],
                    'quantity': 2,
                    'serial_numbers': "INV-NEW-01\nINV-NEW-02" # Multiline string supported
                }
            ]
        }
        res = self.client.post('/api/purchases', json=payload)
        self.assertEqual(res.status_code, 200)
        pur_id = res.get_json()['purchase_id']
        pur_num = res.get_json()['purchase_number']
        self.assertTrue(pur_num.startswith('PUR-'))

        # Fetch purchase details
        det_res = self.client.get(f'/api/purchases/{pur_id}')
        self.assertEqual(det_res.status_code, 200)
        det = det_res.get_json()
        self.assertEqual(det['formatted_date'], '30-09-2026')
        self.assertEqual(det['total_items'], 2)
        self.assertEqual(det['total_quantity'], 202)

        # Check serial numbers endpoint
        ser_res = self.client.get(f'/api/purchases/{pur_id}/items/{inv_item["id"]}/serials')
        self.assertEqual(ser_res.status_code, 200)
        serials_list = ser_res.get_json()
        self.assertEqual(len(serials_list), 2)
        self.assertEqual(serials_list[0]['serial_number'], 'INV-NEW-01')

if __name__ == '__main__':
    unittest.main()
