const data=[["HQ-IT-1", "DR-SRV1", "Successful", "Successful", "Failed", "Successful"], ["MUM-IT-1", "HQ-SRV1", "Successful", "Successful", "Failed", "Successful"], ["LON-IT-1", "TYO-SRV1", "Successful", "Successful", "Failed", "Successful"], ["SIN-IT-2", "LON-SRV1", "Successful", "Successful", "Successful", "Successful"], ["SEA-IT-2", "MUM-SRV1", "Successful", "Successful", "Successful", "Successful"], ["TYO-IT-2", "SIN-SRV1", "Successful", "Successful", "Successful", "Successful"], ["DR-IT-2", "SEA-SRV1", "Successful", "Successful", "Successful", "Successful"], ["HQ-HR-1", "HQ-FIN-1", "Failed", "Failed", "", "Failed"], ["HQ-HR-1", "HQ-SRV1", "Successful", "Successful", "", "Successful"], ["HQ-FIN-1", "HQ-HR-1", "Failed", "Failed", "", "Failed"], ["HQ-FIN-1", "HQ-SRV1", "Successful", "Successful", "", "Successful"], ["MUM-HR-1", "HQ-IT-1", "Failed", "Failed", "", "Failed"], ["MUM-HR-1", "HQ-SRV1", "Successful", "Successful", "", "Successful"], ["MUM-FIN-1", "HQ-SRV1", "Successful", "Successful", "", "Successful"]]
const el=id=>document.getElementById(id)
const nodes=['HQ-R1','HQ-R2','MUM-R1','LON-R1','SEA-R1','DR-R1','DR-R2','SIN-R1','TYO-R1']
const xy=[[60,94],[170,45],[309,45],[466,77],[478,188],[370,254],[236,254],[102,245],[59,174]]
const stories=[
'Mumbai reaches Hyderabad via HQ-R2. The measured OSPF cost to the HQ server subnet was 2.',
'Mumbai Gi0/2 is down. Traffic takes the long path via London to HQ-R1. Cost rose to 8 and all five pings returned.',
'HQ-R1 is offline. HQ-R2 remains connected to Mumbai. Four of seven site probes replied initially, then all seven replied on repeat.']
function tabs(id,fn){
 const buttons=Array.from(el(id).children)
 function show(i){buttons.forEach((b,j)=>b.setAttribute('aria-pressed',String(i===j)));fn(i)}
 buttons.forEach((b,i)=>b.onclick=()=>show(i));show(0)
}
tabs('modes',m=>{
 let lines='',boxes=''
 const route=m===1?[2,3,4,5,6,7,8,0]:[2,1]
 xy.forEach(([x,y],i)=>{
  const j=(i+1)%9, [u,v]=xy[j], down=m===1&&i===1||m===2&&(i===8||i===0)
  const active=route.includes(i)&&route.includes(j)&&!down
  const reverse=m!==1&&active
  lines+='<path d="M'+(reverse?[u,v]:[x,y])+' L'+(reverse?[x,y]:[u,v])+'" stroke="'+(down?'#f88c73':active?'#72edc6':'#507087')+'" stroke-width="3" '+(down?'stroke-dasharray="3 6"':active?'class="route"':'')+'/>'
  boxes+='<g transform="translate('+x+' '+y+')"><rect x="-45" y="-19" width="90" height="38" rx="9" fill="#0b2030" stroke="'+(m===2&&!i?'#ff896e':route.includes(i)?'#72edc6':'#57788b')+'"/><text y="6">'+nodes[i]+'</text></g>'
 })
 el('map').innerHTML=lines+boxes+'<text x="266" y="143">'+['MUM → HQ','LINK DOWN','HQ-R1 OFF'][m]+'</text><text x="266" y="170" style="fill:#72edc6">'+['COST 2','COST 8','4/7 → 7/7'][m]+'</text>'
 el('story').textContent=stories[m]
})
el('motion').onclick=()=>{el('motion').textContent=el('map').classList.toggle('paused')?'Play flow':'Pause flow'}
const sites=['Hyderabad · HQ','Mumbai','London','Seattle','Bengaluru · DR','Singapore','Tokyo']
const select=el('location')
select.innerHTML=sites.map((s,i)=>'<option value="'+(i+1)+'">'+s+'</option>').join('')
select.onchange=()=>{
 const n=Number(select.value)
 el('site').textContent='10.'+n+'.40.10 · Local DNS / '+([1,5].includes(n)?'HSRP pair':'Single gateway')+' · IT 10.'+n+'.10.0/24 · HR 10.'+n+'.20.0/24 · Finance 10.'+n+'.30.0/24 · Management VLAN 99'
}
select.onchange()
tabs('sets',policy=>{
 const h=['Source','Target',policy?'Expected':'Baseline',policy?'Observed':'HQ-R1 removed','Repeat']
 const fmt=x=>'<td class="'+(x==='Failed'?'miss':'')+'">'+(policy?(x==='Failed'?'Block':'Allow'):(x==='Failed'?'Miss':'Reply'))+'</td>'
 el('matrix').innerHTML='<thead><tr>'+h.map(x=>'<th>'+x+'</th>').join('')+'</tr></thead><tbody>'+data.slice(policy?7:0,policy?14:7).map(([src,dst,e,b,f,r])=>'<tr><td>'+src+'</td><td>'+dst+'</td>'+[policy?e:b,policy?b:f,r].map(fmt).join('')+'</tr>').join('')+'</tbody>'
 el('note').textContent=policy?'All seven outcomes matched the rules. Repeat shows the same controls with HQ-R1 offline.':'The repeat was taken with HQ-R1 still offline. Recovery time was not measured.'
})
