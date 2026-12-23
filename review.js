const ITEMS=[
 ["balance","身体平衡","躯干明显侧倒或迈步救稳","躯干短暂侧移后回正","躯干平稳上升，无纠正步"],
 ["legs","下肢屈伸","起身时明显停顿或二次下沉","屈伸过渡略有顿挫","屈膝后连续伸展"],
 ["arm","投篮臂路径","伸肘时前臂明显横摆","有侧偏后回到投篮方向","前臂沿投篮方向稳定伸展"],
 ["coordination","上下肢协调","下肢起伸与投篮臂上举明显脱节","衔接短暂迟滞","起身与上举连续衔接"],
 ["release","球手分离","球离手前明显停球或变向","离手前有小幅修正","球随手上行并顺畅离手"],
 ["follow","随挥","球刚离手即明显回拉或横撤","随挥可见但很快收臂","离手后前臂沿投篮方向自然延伸并短暂保持"]
];
const IDS=DATA.clips.map(c=>c.id),CHOICES=["1","2","3","4","5","NA"];
let who="",forms={},order=IDS.slice(),active=order[0],noticeTimer,stored=true;
const validCode=c=>/^[A-Za-z0-9][A-Za-z0-9_-]{0,63}$/.test(c)&&c!=="NA";
const storageKey=c=>"OpenShotScore.v1."+SET_ID+"."+c;
function message(s){clearTimeout(noticeTimer);$("reviewStatus").textContent=s;noticeTimer=setTimeout(()=>$("reviewStatus").textContent="",4200)}
function hasNA(r){return ITEMS.some(([id])=>r[id]==="NA")}
function reasonOK(r){return !hasNA(r)||!["","NA"].includes((r.reason||"").trim())}
function finished(id){const r=forms[id];return r&&ITEMS.every(([k])=>CHOICES.includes(r[k]))&&reasonOK(r)}
function summarize(){
 const total=IDS.filter(finished).length, r=forms[active]||{};
 $("done").textContent=total+" / "+IDS.length;
 $("percent").max=IDS.length;$("percent").value=total;
 $("choose").replaceChildren(...order.map(id=>new Option(id+(finished(id)?"   ✓":""),id,false,id===active)));
 $("export").disabled=!who||total!==IDS.length;
 $("backup").disabled=!who;
 const pos=order.indexOf(active);
 $("prev").disabled=pos===0;
 $("next").textContent=pos===IDS.length-1?"查漏项":"下一条 →";
 $("next").disabled=pos===IDS.length-1&&(!who||total===IDS.length);
 $("why").className=reasonOK(r)?"":"missing";
 $("why").textContent=reasonOK(r)?"选择 NA 时请注明项目和原因":"请说明哪些项目无法判断及原因";
 $("saved").textContent=who?(stored?"已存本机 · 本条 "+ITEMS.filter(([k])=>r[k]).length+"/6":"仅在内存，请备份进度"):"尚未开始";
 $("saved").className=who&&stored?"strong":"";
 for(const b of document.querySelectorAll("button.grade")){
    b.disabled=!who;b.setAttribute("aria-pressed",String(r[b.dataset.item]===b.dataset.value));
 }
}
function snapshot(){return JSON.stringify({version:1,set:SET_ID,rater:who,forms,active})}
function save(){
 if(!who)return;
 try{localStorage.setItem(storageKey(who),snapshot());stored=true}
 catch(e){if(stored)message("浏览器未允许本地存储，离开页面前请备份进度。");stored=false}
}
function load(id){
 active=id;playback(false);decode(DATA.clips[IDS.indexOf(active)]);
 newClip=true;indexFrame=DATA.before-4;$("speed").value="1";
 $("reason").value=(forms[active]||{}).reason||"";
 $("reason").disabled=!who;save();summarize();paint();
}
function fields(){
 for(const [id,name] of ITEMS){
   const el=document.createElement("div");el.className="rating";el.setAttribute("role","group");el.setAttribute("aria-label",name);
   const b=document.createElement("button");b.className="dim";b.textContent=name;b.title="查看"+name+"的评分标准";b.onclick=()=>guide(id);
   el.append(b);
   for(const value of CHOICES){
     const btn=document.createElement("button");btn.type="button";btn.textContent=value;btn.dataset.value=value;
     btn.dataset.item=id;btn.className="grade";btn.setAttribute("aria-label",name+" "+value);
     btn.onclick=()=>{
        if(!who)return;
        const r=forms[active]||(forms[active]={});
        if(r[id]===value)delete r[id];else r[id]=value;
        save();summarize();
     };
     el.append(btn);
   }
   $("rows").append(el);
 }
}
function checkBackup(o){
 if(!o||o.version!==1||o.set!==SET_ID||typeof o.rater!=="string"||!validCode(o.rater)||!IDS.includes(o.active)||
    !o.forms||typeof o.forms!=="object"||Array.isArray(o.forms))throw Error();
 for(const [key,r] of Object.entries(o.forms)){
   if(!IDS.includes(key)||!r||typeof r!=="object"||Array.isArray(r))throw Error();
   for(const [k,v] of Object.entries(r)){
     if(k==="reason"){if(typeof v!=="string"||v.length>600)throw Error()}
     else if(!ITEMS.some(([id])=>id===k)||!CHOICES.includes(v))throw Error();
   }
 }
 return o;
}
function shuffled(code){
 // Fixed, per-rater order. IDs in the CSV are stable across orders.
 const a=IDS.slice();let h=2166136261;
 for(const c of code+SET_ID)h=Math.imul(h^c.charCodeAt(0),16777619)>>>0;
 for(let i=a.length-1;i>0;i--){
   h=(Math.imul(h,1664525)+1013904223)>>>0;
   const j=Math.floor((h/4294967296)*(i+1));[a[i],a[j]]=[a[j],a[i]];
 }
 return a;
}
function sign(code,o){
 who=code;forms=o?o.forms:{};order=who?shuffled(code):IDS.slice();
 $("rater").value=who;$("rater").disabled=!!who;$("start").textContent=who?"退出评审":"开始 / 继续";
 $("help").textContent=who?"点选 1 至 5 分，重复点击可取消。点击项目名称可查看各档标准。":"输入评审编号后点击“开始 / 继续”，即可填写评分。";
 load(o?o.active:order[0]);
}
function read(code){try{return localStorage.getItem(storageKey(code))}catch(e){return null}}
$("start").onclick=()=>{
 if(who){
    if(!stored&&!confirm("进度仅在内存中，请先备份。仍退出本次评审吗？"))return;
    sign("",null);return;
 }
 const code=$("rater").value.trim();
 if(!validCode(code)){message("请使用字母或数字开头的代号，可含短横线和下划线，不能为 NA。");$("rater").focus();return}
 const raw=read(code);
 try{
   const o=raw?checkBackup(JSON.parse(raw)):null;
   if(o&&o.rater!==code)throw Error();
   sign(code,o);
 }catch(e){message("该编号的进度读取失败，请恢复已备份的进度。")}
};
$("rater").onkeydown=e=>{if(e.key==="Enter")$("start").click()};
$("choose").onchange=e=>load(e.target.value);
$("prev").onclick=()=>load(order[order.indexOf(active)-1]);
$("next").onclick=()=>{
 const n=order[order.indexOf(active)+1]||order.find(i=>!finished(i));
 if(n)load(n);
};
$("reason").oninput=e=>{if(!who)return;(forms[active]||(forms[active]={})).reason=e.target.value;save();summarize()};
function download(text,mime,file){
 const a=document.createElement("a");a.href=URL.createObjectURL(new Blob([text],{type:mime}));a.download=file;
 document.body.append(a);a.click();a.remove();setTimeout(()=>URL.revokeObjectURL(a.href),30000);
}
function encodeCell(raw){
 let value=String(raw).trim();
 if(/^[=+\-@\t\r\n＝＋－＠]/.test(value))value="'"+value;
 return '"'+value.replace(/"/g,'""')+'"';
}
function csvText(){
 if(!who||!IDS.every(finished))throw Error("Incomplete form");
 const rows=[["shot_id","rater_id",...ITEMS.map(([k])=>k),"reason"]];
 for(const id of order)rows.push([id,who,...ITEMS.map(([k])=>forms[id][k]),forms[id].reason||""]);
 return "\uFEFF"+rows.map(row=>row.map(encodeCell).join(",")).join("\r\n")+"\r\n";
}
$("export").onclick=()=>download(csvText(),"text/csv;charset=utf-8","ratings_"+who+".csv");
$("backup").onclick=()=>{if(who)download(snapshot(),"application/json","progress_"+who+".json")};
$("reopen").onclick=()=>$("file").click();
$("file").onchange=async e=>{
 const file=e.target.files[0];e.target.value="";if(!file)return;
 try{
  if(file.size>300000)throw Error();
  const o=checkBackup(JSON.parse(await file.text()));
  if(who&&who!==o.rater){message("请先退出当前评审，再恢复其他编号的进度。");return}
  if(!confirm("将恢复 "+o.rater+" 的备份，替换该编号当前本机进度。继续吗？"))return;
  sign(o.rater,o);message("进度已恢复");
 }catch(e){message("备份不匹配。请使用本批次导出的 JSON 进度文件。")}
};
function modal(title,html){
 playback(false);$("dtitle").textContent=title;$("content").innerHTML=html;$("details").showModal();
}
function guide(item){
 const rows=ITEMS.filter(([id])=>!item||item===id).map(([,name,a,b,c])=>"<tr><td>"+name+"</td><td>"+a+"</td><td>"+b+"</td><td>"+c+"</td></tr>").join("");
 modal("动作评分参考",'<table><thead><tr><th>项目</th><th>1 分</th><th>3 分</th><th>5 分</th></tr></thead><tbody>'+rows+'</tbody></table><p>2 分和 4 分分别介于两侧标准之间。如证据不足，请选 NA 并说明项目与原因。尤其注意，球腕距离参考帧不能证明真实离手时刻。</p><p>只评价看得见的动作，不推断发力大小、瞄准方向、手指控制或腕关节受力。评分依据为本批次的试用量表。</p>');
}
$("guide").onclick=()=>guide();
$("close").onclick=()=>$("details").close();
$("about").onclick=()=>modal("使用与来源",
 '<p>先输入研究者分配的评审代号。每人使用独立设备或浏览器配置，同一代号可以在原设备恢复进度。代号不提供密码保护。评分和文字仅在本地保存，网页本身不联网。</p>'+
 '<p>先正常速度观看一次，再慢放或拖动时间条回看。浅蓝代表球员左侧，绿色代表右侧。橙色标记指向球腕距离超过 0.32 米的参考帧。轨迹存在量测误差，若无法判断请选 NA。</p>'+
 '<p>请独立完成全部 30 条再导出 CSV。中途离开可备份 JSON 文件，尤其在无痕浏览、移动网页或更换设备前。不要把进度提供给其他评分者。</p>'+
 '<p>MLSE Sport Performance Lab · <a href="https://github.com/Sport-Performance-Lab/SPL-Open-Data/tree/d510cc472f80efa867def667f6b3d806085cc94d" target="_blank" rel="noopener noreferrer">SPL Open Data</a>。原始标记经抽样、截取、平移、毫米量化与双视角投影。仅供非商业研究，改编数据沿用 <a href="https://creativecommons.org/licenses/by-nc-sa/4.0/" target="_blank" rel="noopener noreferrer">CC BY-NC-SA 4.0</a>，另请查阅 <a href="https://github.com/Sport-Performance-Lab/SPL-Open-Data/blob/d510cc472f80efa867def667f6b3d806085cc94d/LICENSE" target="_blank" rel="noopener noreferrer">原始许可的额外限制</a>。数据提供者未为本工具背书。</p>');
fields();sign("",null);
