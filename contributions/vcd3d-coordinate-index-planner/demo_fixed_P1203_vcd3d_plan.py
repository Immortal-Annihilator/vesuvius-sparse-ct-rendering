"""Offline exact old P1203 alternative fixed coordinate plan; no acquisition or physical coframe."""
from pathlib import Path
import argparse,hashlib,json
import numpy as np
from verified_vcd3d_resume.index_layout import layout
from strict_vcd3d_coordinate_contract import strict_inner_plan
DESC_SHA='e0833243ed28397e4e3b177b7ca7388ddf33508daab63f81cd40a18c8c79779d';HERE=Path(__file__).parent.resolve()
def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--descriptor',type=Path,required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args();d=layout(a.descriptor,DESC_SHA);centres=np.array([[488,306,467],[490,267,546],[490,235,629]],dtype=np.int64);q=[np.indices((13,)*3).reshape(3,-1).T-6+v for v in centres];out=strict_inner_plan(q,d);expected=json.loads((HERE/'ACTUAL-EXPECTED-P1203-THREE-INNER-COORDINATE-PLAN.json').read_text());
 if out!=expected:raise ValueError('fixed actual engineering geometry differs')
 with a.output.open('x')as f:f.write(json.dumps(out,indent=2)+'\n')
 print('Exact stored',out['stored_points'],'visits',out['actual_all8_corner_visits'],'outer',out['outer_shard_count'],'inner',out['global_inner_count'])
if __name__=='__main__':main()
