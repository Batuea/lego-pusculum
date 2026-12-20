const fs = require('node:fs');
const path = require('node:path');
const routes = {home:'/',leggo:'/leggo/2',facsimile:'/confronto/2',traduco:'/traduco/2',progetto:'/progetto'};
function data(){
  return JSON.parse(fs.readFileSync(path.join(__dirname,'../public/data/edition.json')));
}
function model(edition,view,lang,w,offline=false){
  const sources=Object.values(edition.witnesses);
  const sel=sources.find(s=>s.id===w)||sources[0];
  const url=(v,id=sel.id,l=lang)=>offline ?
    (v==='home'&&l==='it'?'index':l+'-'+v+(['leggo','facsimile'].includes(v)?'-'+id:''))+'.html' :
    routes[v]+(['leggo','facsimile'].includes(v)?'?w='+id:'');
  const strings=require('./locales/'+lang+'.json');
  return {edition,view,lang,sel,sources,url,path:routes[view],strings,__:key=>strings[key],
    leggoHref:url('leggo'),confrontoHref:url('facsimile'),traducoHref:url('traduco'),
    asset:offline?'../public':'',image:offline?'../../../sources/':'/'};
}
module.exports={routes,data,model};
