import json,sys,re
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
from livro import Livro,aplicar
l=Livro(sys.argv[1]);M=str.maketrans({"à":"ā","â":"Ā","ã":"ī","å":"ū","õ":"ṇ","ñ":"ṭ","ü":"ṃ","¤":"ñ","¥":"Ñ","ò":"ḍ","ë":"ḷ","ï":"ṅ"})
b=aplicar(l)[0];W=set()
for x in b.values():
    for w in re.findall(r"[^\s<>/()\[\],.;:“”\"‘?!–—\-]+",re.sub(r"</?\w+>"," ",x["orig"])):
        if re.search(r"[àâãåõñü¤¥]",w): W.add(w)
q=l.trabalho/"ajustes.json";a=json.loads(q.read_text()) if q.exists() else {}
a.setdefault("pt",{});n=0;velhas=set()
pal=sorted(W,key=len,reverse=True)
V={w[:1].upper()+w[1:] for w in pal}|{w[:1].lower()+w[1:] for w in pal}|set(pal)
rx=re.compile(r"(?<![^\W\d_¤¥])("+"|".join(map(re.escape,sorted(V,key=len,reverse=True)))+r")(?![^\W\d_¤¥])")
for i,x in b.items():
    p=rx.sub(lambda m:m[1].translate(M),x["pt"])
    if p!=x["pt"]: a["pt"][str(i)]=p;n+=1
    for w in re.findall(r"[^\s<>/()\[\],.;:“”\"‘?!–—\-]+",re.sub(r"</?\w+>"," ",p)):
        if re.search(r"[¤¥åü]|[àõ](?!$)",w) and not re.search(r"(õe|õe?s)",w): velhas.add(w)
q.write_text(json.dumps(a,ensure_ascii=False,indent=1));print(n,"blocos;",sorted(w.translate(M) for w in W)[:100]);print("suspeitas:",sorted(velhas))
