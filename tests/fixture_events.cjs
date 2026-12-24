// Real page's script executed in a tiny fake document; no rendering, no browser.
const fs=require('fs'), vm=require('vm'), assert=require('node:assert/strict');
const html=fs.readFileSync(__dirname+'/index.html','utf8');
const script=html.match(/<script>([\s\S]*?)<\/script>/)[1];
for(const [scene,id] of [['data','add-member'],['space','task-next'],['learn','AP03-confirm-v1']]){
 for(const bad of [false,true]){
  const result={dataset:{},textContent:''},app={innerHTML:''}, button={addEventListener(name,cb){assert.equal(name,'click');this.click=cb}};
  const sandbox={URLSearchParams, location:{search:'?scene='+scene+'&bad='+(bad?'1':'0')}, document:{body:{},getElementById:id=>id==='primary'?button:null},app,result};
  vm.runInNewContext(script,sandbox);
  button.click();
  assert.equal(result.dataset.taskId,bad?'wrong-task':id);
  assert.equal(app.innerHTML.includes('id="primary"'),true);
  console.log(scene,bad?'negative detected: wrong-task':'correct destination: '+id);
 }
}
