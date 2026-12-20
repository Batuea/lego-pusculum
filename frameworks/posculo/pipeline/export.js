// Render the same views locally, including offline navigation and the language switch.
const fs=require('node:fs'), ejs=require('ejs');
const {routes,data,model}=require('../app/data');
const edition=data();
fs.mkdirSync('offline',{recursive:true});
for(const lang of ['it','en'])for(const view in routes){
  const ids=Object.keys(edition.witnesses);
  for(const id of ['facsimile','leggo'].includes(view)?ids:ids.slice(0,1)){
    const locals=model(edition,view,lang,id,true);
    const filename='app/views/'+view+'.ejs';
    fs.writeFileSync('offline/'+locals.url(view),ejs.render(fs.readFileSync(filename,'utf8'),locals,{filename}));
  }
}
