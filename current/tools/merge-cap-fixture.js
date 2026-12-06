// Uses only the in-memory Current demo adapter. Keep this fixture out of production assets.
const mergeDemoSteps=n=>Array.from({length:n},(_,i)=>({
  name:'示範步驟 '+(i+1),status:i===0?'done':'pending',
  note:i===0?'原步驟備註':'',result:i===0?'原步驟成果':'',
  result_link:i===0?'https://example.com/result':'',rel:i===0?'todo-2':''
}));
Object.assign(rows.find(r=>r.id==='work-doing'),{title:'分鏡案・還可加 1 步',progress_steps:mergeDemoSteps(29)});
Object.assign(rows.find(r=>r.id==='work-need'),{title:'片尾案・已滿 30 步',progress_steps:mergeDemoSteps(30)});
Object.assign(rows.find(r=>r.id==='todo-1'),{title:'整理片尾字幕（示意任務）',why:'確認名單和字幕順序'});
