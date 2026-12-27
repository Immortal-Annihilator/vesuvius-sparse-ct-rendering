import hashlib
import tempfile
import unittest
from pathlib import Path
import numpy as np
import historical_native as m

class ContractTests(unittest.TestCase):
    def test_literal_planes_and_zero_not_missing(self):
        # Artificial byte fixture: a constant valid original containing literal zeros.
        with tempfile.TemporaryDirectory() as t:
            p=Path(t)/'planes.u8'; body=np.zeros((3,128,128),dtype='u1');p.write_bytes(body.tobytes())
            record={'key':[0,0,0], 'range_inclusive':[5*16384,8*16384-1], 'path':str(p), 'sha256':hashlib.sha256(body.tobytes()).hexdigest(), 'url':'https://example.invalid/native/0/0/0/0', 'etag':'"fixture"'}
            src=m.ExactLocalOriginalPlanes([record],(128,128,128),'https://example.invalid/native/0/')
            center=np.array([[[6.25,10.25,20.25]]],dtype='f4'); normal=np.array([[[1.,0.,0.]]],dtype='f4')
            bank=m.required_planes(center,normal,(128,128,128),depth=2,flip=True)
            self.assertEqual(bank,{(0,0,0):{5,6,7}})
            self.assertEqual(m.range_plan(bank)[0]['range_inclusive'],record['range_inclusive'])
            arr=m.render_exact_local(center,normal,src,depth=2,flip=True)
            self.assertEqual(arr.shape,(2,1,1)); self.assertTrue(np.all(arr==0))
            with self.assertRaisesRegex(ValueError,'unknown original donor'):
                src.take(np.array([[8,10,20]]))
            with self.assertRaisesRegex(ValueError,'duplicate/overlapping'):
                m.ExactLocalOriginalPlanes([record,record],(128,128,128),'https://example.invalid/native/0/')
            bad=dict(record,sha256='0'*64)
            with self.assertRaisesRegex(ValueError,'literal SHA mismatch'):
                m.ExactLocalOriginalPlanes([bad],(128,128,128),'https://example.invalid/native/0/')

    def test_no_outside_or_bad_knots(self):
        q=np.array([[[127.,10.,20.]]],dtype='f4');n=np.array([[[1.,0.,0.]]],dtype='f4')
        with self.assertRaisesRegex(ValueError,'outside logical shape'):
            m.required_planes(q,n,(128,128,128),depth=2)
        xyz=np.full((5,5,3),-1,dtype='f4')
        with self.assertRaises(ValueError):
            m.historical_camera(xyz,1,1,1,1,1)

if __name__=='__main__': unittest.main()
