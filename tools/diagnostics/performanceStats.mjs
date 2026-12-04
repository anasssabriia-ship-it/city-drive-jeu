// Pure statistics shared by browser driving diagnostics and Node tests.
export function frameStatistics(intervals) {
  const values=intervals.filter(x=>Number.isFinite(x)&&x>0);
  if(!values.length)return {frames:0,fps:null,medianMs:null,p95Ms:null,p99Ms:null,worstMs:null};
  const sorted=values.slice().sort((a,b)=>a-b),sum=values.reduce((a,b)=>a+b,0);
  const q=p=>sorted[Math.max(0,Math.ceil(sorted.length*p)-1)];
  return {frames:values.length,seconds:sum/1000,fps:values.length*1000/sum,
    medianMs:q(.5),p95Ms:q(.95),p99Ms:q(.99),worstMs:sorted.at(-1),
    over33ms:values.filter(v=>v>1000/30).length,over50ms:values.filter(v=>v>50).length,
    over100ms:values.filter(v=>v>100).length,over500ms:values.filter(v=>v>500).length};
}
