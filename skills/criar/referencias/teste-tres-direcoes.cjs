/* Ensaio opcional, Node stdlib. DOM em memória; não prova pixels nem teclado nativo. */
"use strict";
const assert=require("node:assert/strict"), fs=require("node:fs"), path=require("node:path"), vm=require("node:vm");
const raw=fs.readFileSync(path.join(__dirname,"tres-direcoes.html"),"utf8"), byId=new Map();
const document={activeElement:null,createElement:tag=>new E(tag),getElementById:id=>byId.get(id)};
class E{
 constructor(tag){this.tag=tag;this.children=[];this.events={};this.textContent="";this.attrs={};}
 addEventListener(t,cb){this.events[t]=cb;}setAttribute(k,v){this.attrs[k]=v;} emit(t){this.events[t]?.();}
 append(...n){this.children.push(...n);}replaceChildren(...n){this.children=n;}
 *walk(){yield this;for(const c of this.children)yield* c.walk();}
 querySelector(tag){return [...this.walk()].find(e=>e.tag===tag);}
 focus(){document.activeElement=this;}showModal(){this.open=true;}close(){this.open=false;this.emit("close");}
}
for(const m of raw.matchAll(/<([a-z0-9]+)\b[^>]*\bid="([^"]+)"/g)){assert(!byId.has(m[2]));byId.set(m[2],new E(m[1]));}
const $=id=>document.getElementById(id), body=$("body");
const get=(tag,txt)=>{const r=[...body.walk()].find(e=>e.tag===tag&&e.textContent===txt);assert.ok(r,txt);return r;};
const choose=v=>{$("mode").value=v;$("mode").emit("change");};
const script=raw.match(/<script>([^]*?)<\/script>/)[1];vm.runInNewContext(script,{document});
const target="Revisar frações",step="Desenhar duas metades no papel.";
// A: a mesma tarefa abre uma folha modal, e fechar devolve o foco à linha.
let opener=get("button",target);opener.emit("click");assert.equal($("card").open,true);assert.equal($("step").textContent,step);$("card").close();assert.equal(document.activeElement,opener);
// B: a leitura abre na margem e o quadro continua disponível; sem modal.
choose("B");opener=get("button",target+" · 25 min");opener.emit("click");get("p",step);get("button","Treinar verbos · 10 min");assert.equal($("card").open,false);get("button","Voltar ao quadro").emit("click");assert.equal(document.activeElement,opener);
// C: primeiro a tarefa não está visível; percorrer a sequência, consultar e voltar.
choose("C");assert(![...body.walk()].some(e=>e.textContent===target));get("button","Próxima").emit("click");get("h3",target);get("button","Ver primeiro passo").emit("click");get("p",step);get("button","Voltar à tarefa").emit("click");assert.equal(document.activeElement,get("button","Ver primeiro passo"));
console.log("3/3 jornadas de estrutura em DOM simulado; visual e uso por pessoa NAO_MEDIDO.");
