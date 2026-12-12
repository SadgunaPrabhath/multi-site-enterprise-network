const assert=require('node:assert/strict'),fs=require('node:fs')
const html=fs.readFileSync('index.html','utf8')
for(const [,url] of html.matchAll(/(?:href|src|poster)="([^"]+)"/g))assert(url.startsWith('#')?html.includes('id="'+url.slice(1)+'"'):fs.existsSync(url),url)
const elements={}
for(const [,id] of html.matchAll(/ id="([^"]+)"/g))elements[id]={value:'1',children:Array.from({length:id==='modes'?3:2},()=>({setAttribute(){}})),classList:{toggle(){return true}}}
global.document={getElementById:id=>elements[id]}
require('./app.js')
const {map,modes,sets,matrix,location,site}=elements
for(const [i,expected] of [1,7,1].entries()){
 modes.children[i].onclick()
 assert.equal((map.innerHTML.match(/class="route"/g)||[]).length,expected)
 assert.equal((map.innerHTML.match(/stroke-dasharray/g)||[]).length,i)
}
for(let i=1;i<=7;i++){location.value=i;location.onchange();assert(site.textContent.includes('10.'+i+'.40.10'))}
assert.equal((matrix.innerHTML.match(/>Miss</g)||[]).length,3)
sets.children[1].onclick()
assert.equal((matrix.innerHTML.match(/>Block</g)||[]).length,9)
assert.equal((matrix.innerHTML.match(/>Allow</g)||[]).length,12)
elements.motion.onclick()
assert.equal(elements.motion.textContent,'Play flow')
console.log('Site links, route states, seven sites, motion and both evidence tables passed')
