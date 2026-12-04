export function pointAt(uv, triangles) {
  for(const t of triangles){
    const [a,b,c]=t.uv;
    const den=(b.y-c.y)*(a.x-c.x)+(c.x-b.x)*(a.y-c.y);
    if(Math.abs(den)<1e-12)continue;
    const u=((b.y-c.y)*(uv.x-c.x)+(c.x-b.x)*(uv.y-c.y))/den;
    const v=((c.y-a.y)*(uv.x-c.x)+(a.x-c.x)*(uv.y-c.y))/den;
    if(u>=-1e-6 && v>=-1e-6 && u+v<=1+1e-6)return t.p[0].clone().multiplyScalar(u).addScaledVector(t.p[1],v).addScaledVector(t.p[2],1-u-v);
  }
  return null;
}
