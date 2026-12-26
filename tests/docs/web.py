import sys,os,importlib
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
import make
m=importlib.import_module(sys.argv[1]); f=sys.argv[2]
h=make.page_html(m.DOC,m.DOC[0][2])
if f=='Sarabun': h=h.replace("<style>","<style>@font-face{font-family:Sarabun;src:url(Sarabun.ttf)}")
h=h.replace("font-family: Loma, Sarabun,",f"font-family: '{f}',")
open(os.path.join(os.path.dirname(os.path.abspath(__file__)),sys.argv[3]),'w',encoding='utf-8').write(h)
