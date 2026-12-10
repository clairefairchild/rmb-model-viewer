import bpy,json,hashlib
from mathutils import Vector,Matrix
I=.0254
def group(r):return [r]+list(r.children_recursive)
def bounds(obs):
 bpy.context.view_layer.update();ps=[o.matrix_world@Vector(c) for o in obs if o.type=='MESH' for c in o.bound_box]
 return [Vector([min(p[i] for p in ps) for i in range(3)]),Vector([max(p[i] for p in ps) for i in range(3)])]
def bb(r):return bounds(group(r))
def center(r):b=bb(r);return (b[0]+b[1])/2
def simple(b):return {'min':list(b[0]),'max':list(b[1]),'inches':list((b[1]-b[0])/I)}
def hashjson(d):return hashlib.sha256(json.dumps(d,sort_keys=True).encode()).hexdigest()
def meshhash(o):
 return hashjson({'v':[list(v.co) for v in o.data.vertices],'p':[(list(p.vertices),p.material_index,p.use_smooth) for p in o.data.polygons],'uv':[[list(p.uv) for p in u.data] for u in o.data.uv_layers],'m':[m.name if m else None for m in o.data.materials]})
def fingerprint(o):
 return hashjson({'type':o.type,'parent':o.parent.name if o.parent else None,'hide_render':o.hide_render,'hide_viewport':o.hide_viewport,'props':{k:str(v) for k,v in o.items()},'world':[list(r) for r in o.matrix_world],'local':[list(r) for r in o.matrix_local],'mesh':meshhash(o) if o.type=='MESH' else None})
def matfinger(m):
 ns=[]
 if m.use_nodes:
  for n in m.node_tree.nodes:
   vals=[]
   for x in n.inputs:
    if hasattr(x,'default_value'):
     v=x.default_value
     try:v=list(v)
     except: v=str(v)
     vals.append((x.name,v))
   ns.append((n.name,n.bl_idname,vals,n.image.name if n.type=='TEX_IMAGE' and n.image else None))
 return hashjson({'diffuse':list(m.diffuse_color),'nodes':ns,'links':[(x.from_node.name,x.from_socket.name,x.to_node.name,x.to_socket.name) for x in m.node_tree.links] if m.use_nodes else []})
