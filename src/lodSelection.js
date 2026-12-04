// A small overlap avoids oscillating detail at a boundary while driving.
// It retains the current level inside the band; initial selection is exact.
export function selectLod(distance,limits,previous=null,hysteresis=.10) {
 if(!Number.isInteger(previous)||previous<0||previous>limits.length){let level=0;while(level<limits.length&&distance>=limits[level])level++;return level;}
 let level=previous;
 while(level<limits.length&&distance>=limits[level]*(1+hysteresis))level++;
 while(level>0&&distance<limits[level-1]*(1-hysteresis))level--;
 return level;
}
export function nearDetail(distance,wasNear,limit,margin=.1) {
 return distance < limit*(wasNear===true?1+margin:wasNear===false?1-margin:1);
}
