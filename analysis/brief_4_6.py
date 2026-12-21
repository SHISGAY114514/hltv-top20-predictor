"""Recreate the four-page reader brief from a verified HTPM 4.6 release.

Run python -B -m analysis.brief_4_6 PATH.pdf on Windows with reportlab.
Uses Microsoft YaHei, Arial and Consolas. No network, scoring or corpus mutation.
"""
import argparse
import json
import os
from pathlib import Path

from reportlab.lib.colors import HexColor
from reportlab.lib.pagesizes import A4
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen.canvas import Canvas

ROOT = Path(__file__).resolve().parents[1] / "output/forecast_4_6"
TAG = "fe90af4ab4824d5c"
W,H=A4
L,R=34,W-34
CW=R-L
INK="#103340"
NAVY="#102E3C"
GREEN="#006954"
TEAL="#00816C"
MINT="#72E6C4"
LIME="#CCF27C"
RED="#B64327"
BLUE="#2C5495"
LIGHT="#E5F5F0"
GOLD="#FFF1D8"
GREY="#536973"
RULE="#D8E4E6"
ROW="#F3F7F8"
WHITE="#FFFFFF"
CUTS="AEOKPCN"
LABELS=["荣誉","整站","强敌","关键阶段","高峰","稳定","覆盖"]
ENTRIES=["Major","超级精英","精英","大型","中型"]


def font_setup(directory):
    for name,file in (("cn","msyh.ttc"),("cb","msyhbd.ttc"),("ab","arialbd.ttf"),
                      ("an","arial.ttf"),("num","consola.ttf"),("nb","consolab.ttf")):
        pdfmetrics.registerFont(TTFont(name,str(directory/file)))


def data():
    d=json.loads((ROOT/"formal"/TAG/"scores.json").read_text(encoding="utf8"))
    history=json.loads((ROOT/"replay_2025.json").read_text(encoding="utf8"))
    assert d["version"]=="HTPM-4.6" and history["retrospective"]
    return d,history


class Brief:
    def __init__(self,target):
        self.d,self.h=data()
        self.people=self.d["players"]
        self.c=Canvas(str(target),pagesize=A4,invariant=1,pageCompression=1)
        self.c.setTitle("HTPM 4.6 | 2026 年度 TOP 20 预测与模型更新")
        self.c.setAuthor("HTPM")
        self.c.setSubject("2026 年 12 月 21 日的独立预测，含 4.5 对照和 2025 同季回放")
        self.c.setCreator("HTPM 4.6")
        self.c.setViewerPreference("DisplayDocTitle","true")

    def text(self,x,y,value,size=10,font="cn",color=INK,align="l",limit=None,url=None):
        c=self.c
        value=str(value)
        width=pdfmetrics.stringWidth(value,font,size)
        if limit and width>limit+.2:
            raise ValueError((value,round(width,1),limit))
        if align=="r": x-=width
        if align=="c": x-=width/2
        if x<0 or x+width>W or y>H-3 or y<0:
            raise ValueError((value,x,y,width))
        c.setFont(font,size)
        c.setFillColor(HexColor(color))
        c.drawString(x,H-y,value)
        if url:
            c.linkURL(url,(x,H-y-2,x+width,H-y+size+2),relative=0,thickness=0)

    def box(self,x,y,width,height,color,r=0):
        self.c.setFillColor(HexColor(color))
        if r:
            self.c.roundRect(x,H-y-height,width,height,r,stroke=0,fill=1)
        else:
            self.c.rect(x,H-y-height,width,height,stroke=0,fill=1)

    def line(self,x,y,end,color=RULE,w=.6):
        self.c.setLineWidth(w)
        self.c.setStrokeColor(HexColor(color))
        self.c.line(x,H-y,end,H-y)

    def head(self,i,name,title,lead):
        c=self.c
        key=f"page-{i}"
        c.bookmarkPage(key)
        c.addOutlineEntry(name,key,level=0)
        for j,col in enumerate([TEAL,INK,INK]):
            x=L+6*j
            p=c.beginPath()
            p.moveTo(x,H-36);p.lineTo(x+4,H-24);p.lineTo(x+8,H-24);p.lineTo(x+4,H-36);p.close()
            c.setFillColor(HexColor(col));c.drawPath(p,stroke=0,fill=1)
        self.text(L+26,35.7,"HTPM",14,"ab")
        self.text(L+71,35.2,"4.6",10,"nb",TEAL)
        self.text(R,35.2,f"2026.12.21     /     0{i}   {name}",9,"cb",GREY,"r")
        self.line(L,46,R)
        if i!=1:
            self.text(L,82,title,23,"cb",INK,limit=CW)
            self.text(L,106,lead,10.2,"cn",GREY,limit=CW)
        self.line(L,795,R)
        self.text(L,813,"HTPM 4.6   /   独立预测",8.5,"cb",GREEN)
        self.text(L+127,813,"HLTV 年度评选导言",8.2,"cn",GREY,url=self.d["official"]["source"])
        self.text(L+230,813,"统计原表",8.2,"cn",GREY,url=self.d["stats_sources"]["year"])
        self.text(R,813,f"{TAG}       {i} / 4",8.2,"num",GREY,"r")

    def note(self,y,title,lines,height=None,hl=LIGHT):
        self.box(L,y,CW,height or 41+len(lines)*16,hl,7)
        self.text(L+13,y+20,title,11,"cb",GREEN)
        for i,line in enumerate(lines):
            self.text(L+13,y+39+i*16,line,9.6,"cn",INK,limit=CW-26)

    def ranking(self):
        self.head(1,"预测榜单","","")
        self.box(L,60,CW,109,NAVY,9)
        self.text(L+16,81,"COUNTER-STRIKE 2     /     2026",9,"ab",MINT)
        self.text(L+16,117,"年度 TOP 20 预测",28,"cb",WHITE)
        self.text(L+16,145,"前三不变，NiKo 升至第十，xfl0ud 取代 torzsi 入围。",10.6,"cn",WHITE,limit=321)
        self.text(R-17,104,"24",31,"ab",LIME,"r")
        self.text(R-62,103,"主赛事",10,"cb",WHITE,"r")
        self.text(R-17,128,"1,643 图  /  194 人",10.2,"cb",WHITE,"r")
        self.text(R-17,147,"对照 12 月 17 日的 4.5",8.6,"cn","#C6DEE2","r")
        y=186
        self.box(L,y,CW,21,ROW,3)
        xs=[L+14,L+36,193,236,303,353,399,452,506,R-9]
        headers=["名次","选手","4.5","升降","得分","图数","Rating","对前十","淘汰赛","M / E"]
        for j,(x,k) in enumerate(zip(xs,headers)):
            self.text(x,y+14,k,8.5,"cb",GREY,"c" if not j else "l" if j==1 else "r")
        for i,p in enumerate(self.people[:20]):
            top=y+21+22.5*i
            if p["rank"] in (4,10,20):
                self.box(L,top,CW,22.5,LIGHT)
                self.box(L,top,2.5,22.5,TEAL)
            elif i%2:
                self.box(L,top,CW,22.5,"#F8FAFB")
            base=top+15
            self.text(xs[0],base,p["rank"],10.5,"nb",GREEN if i<3 else GREY,"c")
            self.text(xs[1],base,p["name"],10.6,"ab",INK,limit=105)
            self.text(xs[2],base,p["previous_rank"],10,"num",GREY,"r")
            delta=p["rank_change"]
            self.text(xs[3],base,(f"+{delta}" if delta>0 else str(delta) if delta else "-"),
                      10,"nb",GREEN if delta>0 else RED if delta<0 else GREY,"r")
            self.text(xs[4],base,f"{p['score']:.3f}",11,"nb",INK,"r")
            self.text(xs[5],base,p["details"]["year"]["maps"],10,"num",GREY,"r")
            for x,k in zip(xs[6:9],("year","top10","playoff")):
                self.text(x,base,f"{p['details'][k]['rating']:.2f}",10,"num",INK,"r")
            self.text(xs[9],base,f"{p['mvp']}/{p['evp']}",9.4,"num",GREY,"r")
        self.line(L,661,R)
        self.text(L,678,"升降为旧名次减新名次。M / E 表示 MVP / EVP 数量，三个 Rating 3.0 指标均限定 24 站。",8.65,"cn",GREY,limit=CW)
        self.text(L,705,"入围线外",12,"cb")
        for j,p in enumerate(self.people[20:24]):
            x=L+j*133
            self.text(x,727,"#"+str(p["rank"]),10,"nb",TEAL)
            self.text(x+23,727,p["name"],10.2,"ab",INK)
            self.text(x+116,727,f"{p['score']:.3f}",9,"num",GREY,"r")
        self.text(L,756,"前二十与旧榜重合 19 人，16 个位置有变。第 12 至 15 名之间只差 0.361 分。",10.5,"cb",INK,limit=CW)
        self.text(L,777,"比赛截至 12 月 13 日，奖项截至 12 月 17 日。按 12 月 21 日可见的官方分档和统计重新估算。",8.9,"cn",GREY,limit=CW)
        self.c.showPage()

    def duels(self):
        self.head(2,"关键名次","三组对决，哪些分项决定先后","柱条显示左侧选手减右侧选手的加权分差。绿色向上代表领先，棕色向下代表落后。")
        self.note(125,"榜首优势主要来自荣誉和关键阶段",[
          "ZywOo 以 6 枚 MVP 对 3 枚领先 donk。双 Major 合并 1.44 对 1.30，淘汰赛 1.35 对 1.26。",
          "总分差 7.789，其中荣誉占 4.920。m0NESY 有科隆 Major MVP，15 站都达到 1.00，排名第三。"],71)
        notes=[
            ("两人同打 225 图。对前十各 119 图，1.18 对 1.12。淘汰赛各 84 图，1.18 对 1.10。",
             "香港升档并对齐档序后，KSCERATO 仍落后 0.054 分。换用统一实测和新版算法后反超。"),
            ("NiKo 有科隆第二 EVP 和更强峰值。kyousuke 对前十 1.12、淘汰赛 1.16，均优于 NiKo。",
             "仅将荣誉中的 3.30 个百分点转给强敌，kyousuke 反超 0.004 分。"),
            ("xfl0ud 对前十 43 图 1.14，dem0n 为 70 图 1.06。两人全年分别打了 69 图与 120 图。",
             "高档淘汰赛同为 14 图，dem0n 以 1.19 领先 1.06。从荣誉转 1.50 个百分点给覆盖，他会反超。")]
        for j,i in enumerate([4,10,20]):
            a,b=self.people[i-1:i+1]
            y=223+j*186
            self.text(L,y,f"#{i:02}",15,"nb",TEAL)
            self.text(L+42,y,a["name"]+"   /   "+b["name"],16,"ab",INK)
            self.text(R,y,"+"+f"{a['score']-b['score']:.3f}",17,"nb",GREEN,"r")
            self.line(L,y+7,R)
            for idx,(k,label) in enumerate(zip(CUTS,LABELS)):
                x=L+CW/7*(idx+.5)
                m=a["contributions"][k]-b["contributions"][k]
                self.text(x,y+24,label,8.45,"cn",GREY,"c")
                self.line(x-25,y+57,x+25,"#BACDD0",.7)
                bar=abs(m)*17
                if bar>.05:
                    self.box(x-12,y+57-(bar if m>0 else 0),24,bar,TEAL if m>0 else RED,0)
                self.text(x,y+92,f"{m:+.2f}" if abs(m)>.005 else "0.00",10,"nb",GREEN if m>0 else RED if m<0 else GREY,"c")
            for idx,txt in enumerate(notes[j]):
                self.text(L,y+115+idx*17,txt,9.75,"cn",INK,limit=CW)
        self.text(L,777,"分差按未取整数据计算。改变一项权重时，从另一项等额转出，保持七项合计为 100。",8.8,"cn",GREY)
        self.c.showPage()

    def events(self):
        self.head(3,"赛事分档","香港升入精英，科隆排在新加坡之前","各档从上到下为 HLTV 公布的权重次序。站名可点击查看颁奖原文。数值为 HTPM 的基础 MVP 点。")
        xs=[L+15,L+34,295,339,389,449,502,R-8]
        self.box(L,123,CW,21,ROW,3)
        for i,(x,txt) in enumerate(zip(xs,["序","官方赛事","MVP","图","淘汰图","4.5","4.6","变化"])):
            self.text(x,137,txt,8.5,"cb",GREY,"c" if not i else "l" if i==1 else "r")
        holder={a["event"]:p["name"] for p in self.people for a in p["awards"] if a["kind"]=="MVP"}
        top=144
        for ti,(tier,names) in enumerate(self.d["official"]["within_tier"].items()):
            self.box(L,top,CW,19,NAVY if ti<2 else "#E4EFF0")
            cl=WHITE if ti<2 else INK
            self.text(L+9,top+13,ENTRIES[ti]+"    /    "+str(len(names))+" 站",9,"cb",cl)
            self.text(R-8,top+13,f"分档份额 {self.d['tier_shares'][tier]*100:.0f}%",8.35,"cn",cl,"r")
            top+=19
            for n,e in enumerate(names,1):
                w=self.d["event_weights"][e]
                if w["tier"]!=w["previous_tier"]:
                    self.box(L,top,CW,18.5,GOLD)
                elif not n%2:
                    self.box(L,top,CW,18.5,"#F7FAFA")
                b=top+12.5
                self.text(xs[0],b,n,9,"num",GREY,"c")
                self.text(xs[1],b,e,8.45,"an",GREEN,limit=168,url=w["source"])
                self.text(xs[2],b,holder[e],8.8,"ab",INK,"r",66)
                self.text(xs[3],b,w["maps"],9,"num",GREY,"r")
                self.text(xs[4],b,w["playoff_maps"],9,"num",GREY,"r")
                old=w["previous_mvp"]
                new=w["mvp_base_points"]
                self.text(xs[5],b,f"{old:.3f}",9.2,"num",GREY,"r")
                self.text(xs[6],b,f"{new:.3f}",9.4,"nb",INK,"r")
                self.text(xs[7],b,f"{new-old:+.3f}",9.1,"nb",GREEN if new>old else RED,"r")
                top+=18.5
        self.line(L,top,R)
        self.note(701,"同档 71 对赛事，旧版有 12 对与新公告顺序相反，本版全部对齐",[
            "档内间距采用同档平均强度的 1%。基础点用于比较赛事，具体获奖者另受个人表现与争奖评语影响。",
            "香港是唯一升档赛事。两站布加勒斯特与两季 Rivals 分开统计。Major 仅使用第三阶段起的正赛。"],75)
        self.c.showPage()

    def model(self):
        self.head(4,"模型验证","回放中，平均名次误差少了 1 位","按 2025 当季数据回看，改善集中在名次顺序。两版都在官方前二十中命中 19 人。")
        self.text(L,142,"01    从官方规则到模型设定",13,"cb",INK)
        messages=[
            "HLTV 的 Striker 与 NER0 看重奖项质量、强敌、大赛深轮次、稳定性与样本，全年不偏重近期。",
            "评委会投票针对其他七个奖项。具体打分公式、档内间距、参评硬线未公布。以下比例由 HTPM 设定。"]
        for i,txt in enumerate(messages):
            self.text(L,164+i*16,txt,9.5,"cn",INK,limit=CW)
        x=L
        for i,(k,color) in enumerate(zip(CUTS,["#016E5D","#174A5D","#345D9D","#447687","#8B5226","#704F84","#854B61"])):
            v=self.d["weights"][k]
            width=CW*v/100
            self.box(x,198,width-1,25,color)
            self.text(x+width/2,215,k,10,"ab",WHITE,"c")
            x+=width
        for i,(k,lab) in enumerate(zip(CUTS,LABELS)):
            self.text(L+i*CW/7+CW/14,240,f"{lab} {self.d['weights'][k]}",8.6,"cb",INK,"c")
        self.text(L,273,"02    用同一批主赛比较所有选手",13,"cb")
        for j,(label,msg) in enumerate([
            ("统一样本","83 张 HLTV 表覆盖 1,643 图和 35,612 回合。旧逐图层为 1,501 图。停用旧年度校正 H。"),
            ("强敌与淘汰赛","先看对前十，再按对前五的差值修正。决赛、高档淘汰赛和小样本按图数收缩。"),
            ("奖项质量","24 个 MVP、133 个 EVP 和 1 个明示 VP。22 条原文判断调节奖项强弱，不增加奖章。"),
            ("高峰与荣誉","高峰超过 85 后逐渐压缩。荣誉采用一半指数、一半线性，删除额外的跨档倍率。"),
            ("观察线","正式 MVP 或 EVP 得主有出场即入榜，其他人至少 2 站且 20 图。旧榜 186 人全部保留。")]):
            y=299+j*23
            self.text(L,y,label,9.5,"cb",GREEN)
            self.text(L+73,y,msg,9.25,"cn",INK,limit=CW-73)
        self.line(L,410,R)
        self.text(L,439,"03    2025 同季回放",13,"cb")
        self.text(R,439,"名次误差按官方前 20 的每个人计算",8.5,"cn",GREY,"r")
        cols=[L+8,258,325,395,466,R-9]
        self.box(L,455,CW,22,ROW)
        for j,word in enumerate(["方案","前 20","前 10","平均误差","同位数","前 30 顺序"]):
            self.text(cols[j],470,word,8.8,"cb",GREY,"r" if j else "l")
        variants=[("4.5_fixed_H","4.5 发布对照，固定 H"),("4.5_recomputed_H","4.5 按策略重算 H"),
                  ("4.5_core","4.5 不计 H"),("4.6","4.6 主方案"),("4.6_flat_order","4.6 同档等权"),
                  ("4.6_old_award_curve","4.6 旧倍率和纯指数曲线")]
        for i,(k,label) in enumerate(variants):
            z=self.h["variants"][k]
            top=477+i*22
            if k=="4.6":self.box(L,top,CW,22,LIGHT)
            vals=[label,f"{z['top20_hits']}/20",f"{z['top10_hits']}/10",f"{z['mae_top20']:.2f}",
                  str(z["exact_top20"]),f"{z['ordered_pairs_top30']}/435"]
            for j,v in enumerate(vals):
                font=("nb" if j else "cb") if k=="4.6" else ("num" if j else "cn")
                self.text(cols[j],top+14.5,v,9.5 if j else 9.2,font,GREEN if k=="4.6" else INK,"r" if j else "l")
        self.line(L,610,R)
        self.note(625,"怎样理解预测误差",[
            "4.6 回放前六同位，漏 YEKINDAR，多选 HeavyGod。2025 的当季档序已公开，且该年参与参数选择。",
            "这次回放无法证明未来准确率。2026 的 20 组试算中有 19 组让 xfl0ud 入选，次数不能换算成概率。"],74)
        self.text(L,728,"点击核对原文",10,"cb")
        sources=[("2026 导言",self.d["official"]["source"]),("年度专题",self.d["official"]["other_sources"]["criteria"]),
                 ("评委奖规则",self.d["official"]["other_sources"]["separate_panel"]),
                 ("新加坡 EVP",self.d["official"]["other_sources"]["latest_evp"]),("2025 官方榜",self.h["event_order_source"])]
        for i,(label,url) in enumerate(sources):
            self.text(L+i*106,750,label,9.35,"cb",GREEN,url=url)
        self.text(L,776,"资料截至 2026 年 12 月 21 日。HTPM 为独立模型。统计、颁奖报道及赛事档序来自 HLTV。",8.8,"cn",GREY,limit=CW)
        self.c.showPage()

    def save(self):
        self.ranking()
        self.duels()
        self.events()
        self.model()
        self.c.save()


def main():
    ap=argparse.ArgumentParser(description="Render a print brief from the offline HTPM 4.6 snapshot.")
    ap.add_argument("destination",type=Path)
    ap.add_argument("--fonts",type=Path,default=Path("C:/Windows/Fonts"))
    args=ap.parse_args()
    os.environ.setdefault("SOURCE_DATE_EPOCH", "1797811200")  # Season snapshot, 2026-12-21 UTC
    font_setup(args.fonts)
    args.destination.parent.mkdir(parents=True,exist_ok=True)
    Brief(args.destination).save()


if __name__=="__main__":
    main()
