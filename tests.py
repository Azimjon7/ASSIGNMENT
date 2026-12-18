import unittest,tempfile
from fastapi.testclient import TestClient
import app
from core import *
class Checks(unittest.TestCase):
    def test_data(self):
        initialize()
        d=dataset()
        self.assertTrue(d.id.is_unique and d.key.is_unique)
        self.assertEqual(salary('10 000 000 – 15 000 000 UZS'),12.5)
        self.assertEqual(salary('1 000 USD'),12.196)
        self.assertTrue(np.isnan(salary('')))
    def test_mask(self):
        self.assertEqual(features('Senior Python Developer'),features('Junior Python Developer'))
        self.assertIsNone(level('Middle / Senior Backend'))
    def test_input(self):
        c=TestClient(app.api)
        for t in ['','Chef','x'*1700,1234]:
            self.assertEqual(c.post('/predict',json={'text':t}).status_code,422)
    def test_predict(self):
        old=app.DB
        try:
            with tempfile.TemporaryDirectory() as tmp:
                app.DB=Path(tmp)/'demo.db';app.prepare()
                c=TestClient(app.api)
                x=c.post('/predict',json={'text':'Python developer\nDjango SQL Docker'}).json()
                self.assertIn(x['level'],MARKERS)
                self.assertGreater(x['pay'],0)
                if x['version']=='v1': self.assertEqual((x['level'],x['pay']),('Middle',19))
                payload={'id':x['id'],'pay':15,'level':'Middle'}
                self.assertEqual(c.post('/label',json=payload).status_code,200)
                self.assertEqual(c.post('/label',json=payload).status_code,409)
                self.assertEqual(c.get('/monitor').json()[0]['reviews'],1)
        finally:app.DB=old
if __name__=='__main__':unittest.main()
