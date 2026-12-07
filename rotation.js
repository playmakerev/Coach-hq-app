// Assign mandatory-quarter masks per available player. Each bit represents a quarter.
function generateRotation(available, rules) {
  const {mandatoryQuarters, minQuarters, minRestQuarters, onCourt, totalQuarters} = rules;
  if (![mandatoryQuarters, minQuarters, minRestQuarters, onCourt, totalQuarters].every(Number.isInteger)
      || mandatoryQuarters < 1 || mandatoryQuarters > 5 || onCourt < 1 || totalQuarters < mandatoryQuarters
      || minQuarters < 1 || minRestQuarters < 0 || minQuarters + minRestQuarters > mandatoryQuarters
      || available.length * minQuarters > mandatoryQuarters * onCourt
      || available.length * (mandatoryQuarters - minRestQuarters) < mandatoryQuarters * onCourt) return null;
  const pairs = rules.neverTogether || [];
  const players = available.slice().sort((a,b) => pairs.some(p=>p.includes(b)) - pairs.some(p=>p.includes(a)));
  const groups = Array.from({length:mandatoryQuarters},()=>[]);
  const masks = [];
  for (let mask=1;mask < 2 ** mandatoryQuarters;mask++) {
    const slots = groups.map((_,i)=>i).filter(i=>mask & (1 << i));
    if (slots.length>=minQuarters && slots.length<=mandatoryQuarters-minRestQuarters) masks.push(slots);
  }
  function assign(index) {
    if (index===players.length) return groups.every(group=>group.length===onCourt);
    const id=players[index], remaining=players.length-index-1;
    const legal=masks.filter(slots=>groups.every((group,i)=>{
      if (!slots.includes(i)) return group.length+remaining>=onCourt;
      return group.length<onCourt && !pairs.some(pair=>pair.includes(id)&&pair.every(member=>member===id||group.includes(member)));
    }));
    legal.sort((a,b)=>a.reduce((sum,i)=>sum+groups[i].length,0)-b.reduce((sum,i)=>sum+groups[i].length,0));
    for (const slots of legal) {
      slots.forEach(i=>groups[i].push(id));
      if (assign(index+1)) return true;
      slots.forEach(i=>groups[i].pop());
    }
    return false;
  }
  if (!assign(0)) return null;
  const quarters=groups.map((playerIds,i)=>({number:i+1,playerIds}));
  while(quarters.length<totalQuarters) quarters.push({number:quarters.length+1,playerIds:groups[0].slice()});
  return quarters;
}
