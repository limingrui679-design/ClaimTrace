"use strict";
const names = {Shared:"Fit all", Reserve:"Reserve", Blanket:"24 min", Flat:"Flat", Compare:"Compare", Search:"Search"};
const el = id => document.getElementById(id);
const say = (id,value) => { el(id).textContent = value; };
const peak = row => Math.max(...Object.values(row.minutes));
const node = (tag, text, style="") => {
  const child = document.createElement(tag);
  child.textContent = text;
  child.className = style;
  return child;
};
function ledger(row,limit) {
  const worst = peak(row);
  el("summary").classList.toggle("over",worst>limit);
  say("headline",row.checked+" checks "+(worst<=limit?"fit every clock.":"could run "+(worst-limit)+" minutes over."));
  const [u,l,a] = row.counts;
  say("mix",u+" unmatched · "+l+" linked · "+a+" ambiguous");
  el("rows").replaceChildren(...Object.entries(row.minutes).map(([clock,t]) => {
    const line=node("div","","clock");
    const track=node("div","","track");
    track.setAttribute("aria-hidden","true");
    for(const [amount,style] of [[Math.min(t,limit),"used"],[Math.max(0,t-limit),"excess"]]){
      const fill=node("span","",style);
      fill.style.width=100*amount/1200+"%";
      track.append(fill);
    }
    line.append(node("span",clock),track,node("span",t+" min",t>limit?"late":""));
    return line;
  }));
  say("diagnosis",worst>limit?"Striped minutes exceed the shift. The comparison below counts the full planned queue.":
    "Under the longest modeled schedule, "+(limit-worst)+" minutes remain.");
}
function download(data,row,rule,plan) {
  const link=el("csv");
  if(link.href) URL.revokeObjectURL(link.href);
  link.removeAttribute("href");
  link.hidden=!row.selection;
  if(!row.selection)return;
  const lines=["key,agency,link,flat_minutes,compare_minutes,search_minutes"];
  for(const {key,agency,link:kind} of row.selection){
    const j=data.tiers.indexOf(kind);
    if(j<0||!/^[0-9a-f-]+$/.test(key)||!/^[A-Z]+$/.test(agency))throw Error("Invalid selection");
    lines.push([key,agency,kind,...Object.values(data.prices).map(p=>p[j])].join(","));
  }
  link.href=URL.createObjectURL(new Blob([lines.join("\r\n")+"\r\n"],{type:"text/csv"}));
  link.download="ClaimTrace-"+rule+"-"+plan+".csv";
  link.textContent="Download "+row.checked+" selected records";
}
function render(data){
  const group=data.groups[+el("group").value],rule=el("rule").value,plan=el("plan").value;
  const trials=group.rules[rule],row=trials[plan];
  ledger(row,data.limit);
  el("compare").replaceChildren(...Object.entries(trials).map(([id,r])=>{
    const tr=node("tr","",id===plan?"active":"");
    const label=node("th",names[id]);
    label.scope="row";
    tr.append(label,node("td",r.checked),node("td",peak(r),peak(r)>data.limit?"late":""),node("td",r.width.toFixed(3)));
    return tr;
  }));
  say("reveal",row.selection?"Which records would be checked?":"What did the labels reveal?");
  say("evidence","This group contains "+group.ambiguous+" ambiguous links among "+group.rows+
       " records. Fit all selects "+trials.Shared.counts[2]+" of these. Reserve selects "+trials.Reserve.counts[2]+".");
  if(row.selection){
    const contrast=group[plan];
    const interval=contrast?contrast.possible_score_minus_influence:null;
    say("outcome",contrast?"The two priorities share "+contrast.overlap+" records. Their high-impact counts could differ by "+
      interval[0]+" to +"+interval[1]+" (score minus influence). Those declarations remain unresolved.":
      "All 426 declarations are unresolved. Each row in the download lists an inventory key, the agency, the link class and three modeled times.");
  }else{
    const [lo,hi]=row.range;
    say("outcome","Revealing the labels after selection gives "+row.found+" high-impact "+(row.found===1?"declaration":"declarations")+
      ". Equally optimal choices "+(lo===hi?"give the same count.":"can give anywhere from "+lo+" to "+hi+"."));
  }
  download(data,row,rule,plan);
}
fetch("shift.json").then(r=>{
  if(!r.ok)throw Error();
  return r.json();
}).then(data=>{
  render(data);
  document.querySelector("form").addEventListener("change",()=>render(data));
}).catch(()=>say("headline","The queue data could not be loaded. Please refresh or open the results below."));
