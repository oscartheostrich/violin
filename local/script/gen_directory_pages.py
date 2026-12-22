#!/usr/bin/env python3
"""Generate composer / collection / work / list pages via add_page.py."""
import json
import os
import subprocess
import sys
import yaml

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
ADD = os.path.expanduser("~/memex/wiki/scripts/add_page.py")
PAGES = json.load(open(os.path.join(ROOT, "docs/wiki/pages.json")))["pages"]

COMPOSERS = [
    dict(label="巴赫", en_name="Johann Sebastian Bach", nationality="德国", born=1685, died=1750, era="巴洛克",
         slug="巴赫", aliases=["J. S. Bach", "Bach", "约翰·塞巴斯蒂安·巴赫"],
         bio="约翰·塞巴斯蒂安·巴赫（1685–1750）是巴洛克时期德国作曲家、管风琴家与小提琴家，其无伴奏小提琴奏鸣曲与组曲 BWV 1001–1006 是小提琴文献的核心。",
         works=["无伴奏小提琴奏鸣曲与组曲 BWV 1001–1006", "A 小调第一小提琴协奏曲 BWV 1041", "E 大调第二小提琴协奏曲 BWV 1042", "D 小调双小提琴协奏曲 BWV 1043", "第三管弦乐组曲 BWV 1068（G 弦上的咏叹调）", "《圣母颂》（古诺以 BWV 846 为底改编）"],
         links=["https://imslp.org/wiki/Category:Bach,_Johann_Sebastian", "https://www.mutopiaproject.org/"],
         collected=["巴赫/威廉密《G弦上的咏叹调》", "巴赫：E大调第三无伴奏小提琴组曲 回旋曲式加沃特", "巴赫/古诺《圣母颂》（小提琴）"]),
    dict(label="亨德尔", en_name="George Frideric Handel", nationality="德国/英国", born=1685, died=1759, era="巴洛克",
         slug="亨德尔", aliases=["G. F. Handel", "Handel"],
         bio="乔治·弗里德里希·亨德尔（1685–1759）与巴赫同年出生，小提琴奏鸣曲 HWV 358–373 是巴洛克小提琴的重要曲目。",
         works=["小提琴奏鸣曲 HWV 358–373（尤其 D 大调 HWV 371）", "水上音乐 HWV 348–350", "皇家焰火音乐 HWV 351", "清唱剧《弥赛亚》HWV 56"],
         links=["https://imslp.org/wiki/Category:Handel,_George_Frideric"], collected=[]),
    dict(label="维瓦尔第", en_name="Antonio Vivaldi", nationality="意大利", born=1678, died=1741, era="巴洛克",
         slug="维瓦尔第", aliases=["A. Vivaldi", "Vivaldi"],
         bio="安东尼奥·维瓦尔第（1678–1741）是意大利巴洛克作曲家与小提琴家，协奏曲《四季》Op. 8 是标题音乐与独奏小提琴协奏曲的经典。",
         works=["四季 Op. 8（春 RV 269、夏 RV 315、秋 RV 293、冬 RV 297）", "和谐的灵感 Op. 3", "异乎寻常 Op. 4", "小提琴协奏曲 Op. 11、Op. 12"],
         links=["https://imslp.org/wiki/Category:Vivaldi,_Antonio"], collected=["维瓦尔第：《四季·春》第一乐章 快板", "维瓦尔第：《冬》第二乐章 广板"]),
    dict(label="科雷利", en_name="Arcangelo Corelli", nationality="意大利", born=1653, died=1713, era="巴洛克",
         slug="科雷利", aliases=["Arcangelo Corelli", "Corelli"],
         bio="阿尔坎杰洛·科雷利（1653–1713）是意大利巴洛克小提琴学派的奠基人，其 Op. 5 小提琴奏鸣曲影响深远。",
         works=["12 首小提琴与通奏低音奏鸣曲 Op. 5", "12 首大协奏曲 Op. 6", "三重奏鸣曲 Op. 1–4"],
         links=["https://imslp.org/wiki/Category:Corelli,_Arcangelo"], collected=[]),
    dict(label="塔蒂尼", en_name="Giuseppe Tartini", nationality="意大利", born=1692, died=1770, era="巴洛克",
         slug="塔蒂尼", aliases=["Giuseppe Tartini", "Tartini"],
         bio="朱塞佩·塔蒂尼（1692–1770）是意大利小提琴家、作曲家与教师，以《魔鬼的颤音》奏鸣曲和弓法练习著称。",
         works=["G 小调小提琴奏鸣曲《魔鬼的颤音》", "12 首小提琴奏鸣曲 Op. 1", "弓法艺术 L'arte del arco"],
         links=["https://imslp.org/wiki/Category:Tartini,_Giuseppe"], collected=[]),
    dict(label="莫扎特", en_name="Wolfgang Amadeus Mozart", nationality="奥地利", born=1756, died=1791, era="古典",
         slug="莫扎特", aliases=["W. A. Mozart", "Mozart"],
         bio="沃尔夫冈·阿玛德乌斯·莫扎特（1756–1791）为小提琴写有大量协奏曲、奏鸣曲与音乐会作品，K. 216、K. 218、K. 219 协奏曲与 K. 525 小夜曲流传最广。",
         works=["A 大调第五小提琴协奏曲 K. 219", "D 大调第四小提琴协奏曲 K. 218", "G 大调第三小提琴协奏曲 K. 216", "E 小调小提琴奏鸣曲 K. 304", "G 大调弦乐小夜曲 K. 525", "小提琴与中提琴交响协奏曲 K. 364"],
         links=["https://imslp.org/wiki/Category:Mozart,_Wolfgang_Amadeus"], collected=["莫扎特《G大调弦乐小夜曲》第一乐章（第一小提琴）"]),
    dict(label="贝多芬", en_name="Ludwig van Beethoven", nationality="德国", born=1770, died=1827, era="古典/浪漫",
         slug="贝多芬", aliases=["L. van Beethoven", "Beethoven"],
         bio="路德维希·凡·贝多芬（1770–1827）的十首小提琴奏鸣曲、D 大调小提琴协奏曲 Op. 61 与两首浪漫曲奠定了浪漫主义小提琴语汇。",
         works=["D 大调小提琴协奏曲 Op. 61", "F 大调第二小提琴浪漫曲 Op. 50", "G 大调第一小提琴浪漫曲 Op. 40", "F 大调第五小提琴奏鸣曲《春天》Op. 24", "A 大调第九小提琴奏鸣曲《克鲁采》Op. 47"],
         links=["https://imslp.org/wiki/Category:Beethoven,_Ludwig_van"], collected=["贝多芬：F大调第二浪漫曲 Op. 50"]),
    dict(label="帕格尼尼", en_name="Niccolò Paganini", nationality="意大利", born=1782, died=1840, era="浪漫",
         slug="帕格尼尼", aliases=["N. Paganini", "Paganini"],
         bio="尼科洛·帕格尼尼（1782–1840）是意大利小提琴炫技大师，其 24 首随想曲 Op. 1 与协奏曲把双音、泛音与左手拨弦推向新高度。",
         works=["24 首随想曲 Op. 1", "D 大调第一小提琴协奏曲 Op. 6", "B 小调第二小提琴协奏曲 Op. 7", "《钟》La campanella", "《摩西幻想曲》"],
         links=["https://imslp.org/wiki/Category:Paganini,_Niccol%C3%B2"], collected=["帕格尼尼：第24首随想曲"]),
    dict(label="门德尔松", en_name="Felix Mendelssohn", nationality="德国", born=1809, died=1847, era="浪漫",
         slug="门德尔松", aliases=["F. Mendelssohn", "Mendelssohn"],
         bio="费利克斯·门德尔松（1809–1847）的 E 小调小提琴协奏曲 Op. 64 是十九世纪协奏曲名作，另有室内乐与弦乐八重奏。",
         works=["E 小调小提琴协奏曲 Op. 64", "D 小调小提琴协奏曲 Op. 40", "弦乐八重奏 Op. 20", "无词歌"],
         links=["https://imslp.org/wiki/Category:Mendelssohn,_Felix"], collected=["门德尔松：Songs Without Words（无词歌）"]),
    dict(label="勃拉姆斯", en_name="Johannes Brahms", nationality="德国", born=1833, died=1897, era="浪漫",
         slug="勃拉姆斯", aliases=["J. Brahms", "Brahms"],
         bio="约翰内斯·勃拉姆斯（1833–1897）写有三首小提琴奏鸣曲、D 大调小提琴协奏曲 Op. 77 与二十一首匈牙利舞曲。",
         works=["D 大调小提琴协奏曲 Op. 77", "G 大调第一小提琴奏鸣曲 Op. 78", "A 大调第二小提琴奏鸣曲 Op. 100", "D 小调第三小提琴奏鸣曲 Op. 108", "匈牙利舞曲第一、第五号"],
         links=["https://imslp.org/wiki/Category:Brahms,_Johannes"], collected=["勃拉姆斯：摇篮曲"]),
    dict(label="柴可夫斯基", en_name="Pyotr Ilyich Tchaikovsky", nationality="俄罗斯", born=1840, died=1893, era="浪漫",
         slug="柴可夫斯基", aliases=["P. I. Tchaikovsky", "Tchaikovsky"],
         bio="彼得·伊里奇·柴可夫斯基（1840–1893）的 D 大调小提琴协奏曲 Op. 35、忧郁小夜曲 Op. 26 与《回忆留恋的地方》Op. 42 是小提琴曲目常选。",
         works=["D 大调小提琴协奏曲 Op. 35", "忧郁小夜曲 Op. 26", "谐谑圆舞曲 Op. 34", "回忆留恋的地方 Op. 42", "弦乐六重奏《佛罗伦萨的回忆》Op. 70"],
         links=["https://imslp.org/wiki/Category:Tchaikovsky,_Pyotr"], collected=[]),
    dict(label="德沃夏克", en_name="Antonín Dvořák", nationality="捷克", born=1841, died=1904, era="浪漫",
         slug="德沃夏克", aliases=["A. Dvořák", "Dvorak"],
         bio="安东宁·德沃夏克（1841–1904）写有 A 小调小提琴协奏曲 Op. 53、浪漫曲 Op. 11 与马祖卡 Op. 49。",
         works=["A 小调小提琴协奏曲 Op. 53", "F 小调小提琴浪漫曲 Op. 11", "马祖卡 Op. 49", "F 大调弦乐四重奏《美国》Op. 96"],
         links=["https://imslp.org/wiki/Category:Dvo%C5%99%C3%A1k,_Anton%C3%ADn"], collected=[]),
    dict(label="维尼亚夫斯基", en_name="Henryk Wieniawski", nationality="波兰", born=1835, died=1880, era="浪漫",
         slug="维尼亚夫斯基", aliases=["H. Wieniawski", "Wieniawski"],
         bio="亨里克·维尼亚夫斯基（1835–1880）是波兰小提琴家与作曲家，作品兼具炫技与波兰民族风格。",
         works=["D 小调第二小提琴协奏曲 Op. 22", "《传奇》Légende Op. 17", "谐谑塔兰泰拉 Op. 16", "莫斯科回忆 Op. 6", "8 首练习曲-随想曲 Op. 18"],
         links=["https://imslp.org/wiki/Category:Wieniawski,_Henryk"], collected=[]),
    dict(label="萨拉萨蒂", en_name="Pablo de Sarasate", nationality="西班牙", born=1844, died=1908, era="浪漫",
         slug="萨拉萨蒂", aliases=["P. de Sarasate", "Sarasate"],
         bio="帕布罗·德·萨拉萨蒂（1844–1908）是西班牙小提琴炫技大师，作品以西班牙民间舞曲风格闻名。",
         works=["《流浪者之歌》Zigeunerweisen Op. 20", "《卡门幻想曲》Op. 25", "《纳瓦拉》Op. 33", "《马拉加舞曲》Op. 21", "《巴斯克随想曲》Op. 24"],
         links=["https://imslp.org/wiki/Category:Sarasate,_Pablo_de"], collected=[]),
    dict(label="圣桑", en_name="Camille Saint-Saëns", nationality="法国", born=1835, died=1921, era="浪漫",
         slug="圣桑", aliases=["C. Saint-Saëns", "Saint-Saens"],
         bio="卡米尔·圣桑（1835–1921）写有引子与回旋随想曲 Op. 28、哈瓦奈斯 Op. 83 与第三小提琴协奏曲 Op. 61。",
         works=["引子与回旋随想曲 Op. 28", "哈瓦奈斯 Op. 83", "E 小调第二小提琴协奏曲 Op. 58", "B 小调第三小提琴协奏曲 Op. 61", "《动物狂欢节》中的《天鹅》"],
         links=["https://imslp.org/wiki/Category:Saint-Sa%C3%ABns,_Camille"], collected=["圣桑《天鹅》（小提琴版）"]),
    dict(label="弗兰克", en_name="César Franck", nationality="法国/比利时", born=1822, died=1890, era="浪漫",
         slug="弗兰克", aliases=["C. Franck", "Franck"],
         bio="塞萨尔·弗兰克（1822–1890）的 A 大调小提琴奏鸣曲是法国浪漫主义室内乐代表作。",
         works=["A 大调小提琴奏鸣曲", "D 小调第三交响曲", "交响变奏曲"],
         links=["https://imslp.org/wiki/Category:Franck,_C%C3%A9sar"], collected=["弗兰克：A大调小提琴奏鸣曲 第一乐章"]),
    dict(label="马斯涅", en_name="Jules Massenet", nationality="法国", born=1842, died=1912, era="浪漫",
         slug="马斯涅", aliases=["J. Massenet", "Massenet"],
         bio="朱尔·马斯涅（1842–1912）的歌剧《泰伊斯》中的《沉思》是小提琴最著名的小品之一，常见马斯尼克改编版。",
         works=["《沉思》（选自歌剧《泰伊斯》）", "歌剧《维特》", "歌剧《曼侬》"],
         links=["https://imslp.org/wiki/Category:Massenet,_Jules"], collected=["马斯涅《沉思》（选自歌剧《泰伊斯》）"]),
    dict(label="帕赫贝尔", en_name="Johann Pachelbel", nationality="德国", born=1653, died=1706, era="巴洛克",
         slug="帕赫贝尔", aliases=["J. Pachelbel", "Pachelbel"],
         bio="约翰·帕赫贝尔（1653–1706）是德国巴洛克作曲家与管风琴家，D 大调卡农最广为人知。",
         works=["D 大调卡农与吉格", "管风琴众赞歌前奏曲"],
         links=["https://imslp.org/wiki/Category:Pachelbel,_Johann"], collected=["帕赫贝尔《D大调卡农》（第一小提琴）"]),
    dict(label="古诺", en_name="Charles Gounod", nationality="法国", born=1818, died=1893, era="浪漫",
         slug="古诺", aliases=["Ch. Gounod", "Gounod"],
         bio="夏尔·古诺（1818–1893）在巴赫平均律前奏曲之上写成的《圣母颂》流传甚广。",
         works=["《圣母颂》", "歌剧《浮士德》", "歌剧《罗密欧与朱丽叶》"],
         links=["https://imslp.org/wiki/Category:Gounod,_Charles"], collected=["巴赫/古诺《圣母颂》（小提琴）"]),
    dict(label="克莱采尔", en_name="Rodolphe Kreutzer", nationality="法国", born=1766, died=1831, era="古典",
         slug="克莱采尔", aliases=["R. Kreutzer", "Kreutzer"],
         bio="鲁道夫·克莱采尔（1766–1831）是法国小提琴家与作曲家，42 首练习曲是各地音乐学院的必修教材。",
         works=["42 首小提琴练习曲", "19 首小提琴协奏曲", "小提琴与钢琴奏鸣曲"],
         links=["https://imslp.org/wiki/Category:Kreutzer,_Rodolphe"], collected=["克莱采尔：练习曲第2首", "克莱采尔：练习曲第8首"]),
    dict(label="沃尔法特", en_name="Franz Wohlfahrt", nationality="德国", born=1833, died=1884, era="浪漫",
         slug="沃尔法特", aliases=["F. Wohlfahrt", "Wohlfahrt"],
         bio="弗朗茨·沃尔法特（1833–1884）是德国小提琴教育家，Op. 45 与 Op. 54 练习曲是初学阶段的常用教材。",
         works=["60 首练习曲 Op. 45", "40 首初级练习曲 Op. 54", "小提琴教程"],
         links=["https://imslp.org/wiki/Category:Wohlfahrt,_Franz"], collected=[]),
    dict(label="开塞", en_name="Heinrich Ernst Kayser", nationality="德国", born=1815, died=1888, era="浪漫",
         slug="开塞", aliases=["H. E. Kayser", "Kayser"],
         bio="海因里希·恩斯特·开塞（1815–1888）的 36 首练习曲 Op. 20 是中级小提琴训练的标准曲集。",
         works=["36 首练习曲 Op. 20", "小提琴二重奏", "小提琴协奏曲"],
         links=["https://imslp.org/wiki/Category:Kayser,_Heinrich_Ernst"], collected=[]),
    dict(label="费奥里洛", en_name="Federigo Fiorillo", nationality="意大利", born=1755, died=1823, era="古典",
         slug="费奥里洛", aliases=["F. Fiorillo", "Fiorillo"],
         bio="费德里戈·费奥里洛（1755–1823）是意大利小提琴家与作曲家，36 首练习曲 Op. 3 以弓法训练见长。",
         works=["36 首练习曲（随想曲）Op. 3", "小提琴协奏曲", "曼陀林作品"],
         links=["https://imslp.org/wiki/Category:Fiorillo,_Federigo"], collected=["费奥里洛：练习曲第14首"]),
    dict(label="马扎斯", en_name="Jacques Féréol Mazas", nationality="法国", born=1782, died=1849, era="古典/浪漫",
         slug="马扎斯", aliases=["J. F. Mazas", "Mazas"],
         bio="雅克·费雷奥尔·马扎斯（1782–1849）的 Op. 36 75 首练习曲是法国小提琴教学体系的代表。",
         works=["75 首练习曲 Op. 36（分三册）", "12 首小练习曲 Op. 38", "小提琴协奏曲"],
         links=["https://imslp.org/wiki/Category:Mazas,_Jacques_F%C3%A9r%C3%A9ol"], collected=[]),
    dict(label="罗德", en_name="Pierre Rode", nationality="法国", born=1774, died=1830, era="古典",
         slug="罗德", aliases=["P. Rode", "Rode"],
         bio="皮埃尔·罗德（1774–1830）是法国小提琴学派代表，24 首随想曲 Op. 22 与 12 首练习曲影响深远。",
         works=["24 首随想曲 Op. 22", "12 首练习曲", "13 首小提琴协奏曲"],
         links=["https://imslp.org/wiki/Category:Rode,_Pierre"], collected=[]),
    dict(label="东特", en_name="Jacob Dont", nationality="奥地利", born=1815, died=1888, era="浪漫",
         slug="东特", aliases=["J. Dont", "Dont"],
         bio="雅各布·东特（1815–1888）的 Op. 37 预备练习、Op. 35 与 Op. 38 是高阶小提琴技术训练教材。",
         works=["24 首预备练习 Op. 37", "24 首练习曲 Op. 35", "20 首进阶练习曲 Op. 38"],
         links=["https://imslp.org/wiki/Category:Dont,_Jacob"], collected=[]),
    dict(label="舍夫契克", en_name="Otakar Ševčík", nationality="捷克", born=1852, died=1932, era="浪漫/现代",
         slug="舍夫契克", aliases=["O. Ševčík", "Sevcik"],
         bio="奥塔卡尔·舍夫契克（1852–1932）是捷克小提琴教师，Op. 1–4 等专项技术练习影响二十世纪小提琴教学。其卒于 1932 年，按 70 年规则于 2003 年起进入公有领域；仅采用其生前出版的原版。",
         works=["Op. 1 学校四册", "Op. 2 各弓法训练", "Op. 3 换把练习", "Op. 4 双音练习", "Op. 7 三全音音阶练习"],
         links=["https://imslp.org/wiki/Category:%C5%A0ev%C4%8D%C3%ADk,_Otakar"], collected=[]),
]

COLLECTIONS = [
    dict(label="沃尔法特 Op. 45 练习曲集", en_name="60 Studies, Op. 45", teacher="Franz Wohlfahrt", opus="Op. 45", published="c. 1880", slug="沃尔法特Op45练习曲集", year="19世纪", difficulty="初级—中级", collected="27 首（第10–36首等）", links=["https://imslp.org/wiki/60_Studies,_Op.45_(Wohlfahrt,_Franz)"], note="本站 27 首来自 G. Schirmer 1905 年 Blay 编订本（Book I），底本 1931 年前出版；沃尔法特卒于 1884 年，乐谱属公有领域。"),
    dict(label="开塞 Op. 20 练习曲集", en_name="36 Elementary and Progressive Studies, Op. 20", teacher="Heinrich Ernst Kayser", opus="Op. 20", published="19世纪", slug="开塞Op20练习曲集", year="19世纪", difficulty="初级—中级", collected="5 首（第1、2、3、6、7首）", links=["https://imslp.org/wiki/36_Etudes,_Op.20_(Kayser,_Heinrich_Ernst)"], note="开塞卒于 1888 年，底本为 1908 年 B. F. Wood 版（Grün 修订），1931 年前出版，属公有领域。"),
    dict(label="克莱采尔 42 首练习曲", en_name="42 Studies or Caprices", teacher="Rodolphe Kreutzer", opus="—", published="1796 前后", slug="克莱采尔42首练习曲", year="18世纪末", difficulty="中级—高级", collected="2 首（第2、8首）", links=["https://imslp.org/wiki/42_%C3%89tudes_ou_Caprices_(Kreutzer,_Rodolphe)"], note="克莱采尔卒于 1831 年；本站所据为 G. Schirmer 1915 年 Svecenski 编订本，编订者 1955 年以前去世，底本 1931 年前出版，属公有领域。"),
    dict(label="费奥里洛 36 首练习曲", en_name="36 Studies (Caprices), Op. 3", teacher="Federigo Fiorillo", opus="Op. 3", published="1788 前后", slug="费奥里洛36首练习曲", year="18世纪末", difficulty="中级—高级", collected="1 首（第14首）", links=["https://imslp.org/wiki/36_Etudes_(Fiorillo,_Federigo)"], note="费奥里洛卒于 1823 年，作品早已进入公有领域；底本为早期印刷版。"),
    dict(label="马扎斯 Op. 36 练习曲集", en_name="75 Études, Op. 36", teacher="Jacques Féréol Mazas", opus="Op. 36", published="19世纪上半叶", slug="马扎斯Op36练习曲集", year="19世纪", difficulty="初级—中级", collected="目录收录，待转 ABC", links=["https://imslp.org/wiki/75_%C3%89tudes,_Op.36_(Mazas,_Jacques_F%C3%A9r%C3%A9ol)"], note="马扎斯卒于 1849 年，原版乐谱属公有领域；需选 1931 年前底本。"),
    dict(label="罗德 24 首随想曲", en_name="24 Caprices, Op. 22", teacher="Pierre Rode", opus="Op. 22", published="1815 前后", slug="罗德24首随想曲", year="19世纪初", difficulty="高级", collected="目录收录，待转 ABC", links=["https://imslp.org/wiki/24_Caprices,_Op.22_(Rode,_Pierre)"], note="罗德卒于 1830 年，原版属公有领域。"),
    dict(label="东特 Op. 37 预备练习", en_name="24 Preparatory Exercises, Op. 37", teacher="Jacob Dont", opus="Op. 37", published="19世纪", slug="东特Op37预备练习", year="19世纪", difficulty="中级—高级", collected="目录收录，待转 ABC", links=["https://imslp.org/wiki/24_Exercises,_Op.37_(Dont,_Jacob)"], note="东特卒于 1888 年，属公有领域；需 1931 年前底本。"),
    dict(label="舍夫契克 Op. 1 学校", en_name="School of Violin Technics, Op. 1", teacher="Otakar Ševčík", opus="Op. 1", published="1884", slug="舍夫契克Op1学校", year="1884", difficulty="初级—高级", collected="目录收录，版权已核清（原版可收），待转 ABC", links=["https://imslp.org/wiki/School_of_Violin_Technics,_Op.1_(%C5%A0ev%C4%8D%C3%ADk,_Otakar)"], note="舍夫契克卒于 1932 年，70 年后（2003 年起）进入公有领域；只采用其生前出版原版，不收二战后修订版。"),
]

WORK_PAGES = {
    "1-001": dict(label="G弦上的咏叹调（威廉密改编）", slug="G弦上的咏叹调", genre="小提琴与钢琴改编曲", key="C 大调", movements="单乐章", collection="第三管弦乐组曲 BWV 1068 改编", difficulty="初级—中级",
                  imslp="https://imslp.org/wiki/Air_on_the_G_String_(Bach,_Johann_Sebastian)", mutopia="https://www.mutopiaproject.org/cgibin/piece-info.cgi?id=2060",
                  body="原曲为巴赫《第三管弦乐组曲》BWV 1068 中的咏叹调，威廉密（August Wilhelmj，卒于 1908 年）将其移调至 C 大调并改编为 G 弦上的小提琴名曲。本站底本为 Mutopia 编码（CC BY-SA 3.0），并与 Raabe & Plothow 威廉密版（IMSLP #67269）核对；乐谱本身属公有领域。"),
    "1-002": dict(label="E大调第三无伴奏小提琴组曲 BWV 1006", slug="第三无伴奏小提琴组曲", genre="无伴奏组曲", key="E 大调", movements="前奏曲、路尔舞曲、加沃特与回旋曲、小步舞曲一、小步舞曲二、布列舞曲、吉格", collection="无伴奏小提琴奏鸣曲与组曲 BWV 1001–1006", difficulty="高级",
                  imslp="https://imslp.org/wiki/Partita_No.3,_BWV_1006_(Bach,_Johann_Sebastian)", mutopia="https://www.mutopiaproject.org/cgibin/piece-info.cgi?id=1471",
                  body="BWV 1006 是巴赫六首无伴奏小提琴作品的最后一首，本站收录其中的加沃特与回旋曲。底本为 Bach-Gesellschaft 第 27.1 卷（1879，IMSLP #01309），并与 Mutopia #1471 核对；巴赫卒于 1750 年，乐谱属公有领域，编码按 CC BY-SA 3.0。"),
    "1-003": dict(label="F大调第二小提琴浪漫曲 Op. 50", slug="F大调第二浪漫曲", genre="小提琴与管弦乐浪漫曲", key="F 大调", movements="单乐章", collection="", difficulty="中级",
                  imslp="https://imslp.org/wiki/Romance_No.2,_Op.50_(Beethoven,_Ludwig_van)", mutopia="",
                  body="贝多芬 Op. 50 是为独奏小提琴与管弦乐队所作的第二首浪漫曲。本站底本为 Breitkopf & Härtel 贝多芬全集（1862–65，IMSLP #00839），经 Mutopia 核校；贝多芬卒于 1827 年，属公有领域。"),
    "1-004": dict(label="费奥里洛练习曲第14首", slug="费奥里洛第14首练习曲", genre="练习曲", key="", movements="单首", collection="36 首练习曲 Op. 3", difficulty="中级—高级",
                  imslp="https://imslp.org/wiki/36_Etudes_(Fiorillo,_Federigo)", mutopia="",
                  body="本曲为费奥里洛 36 首练习曲 Op. 3 中的第 14 首，以连弓与换把训练为主。费奥里洛卒于 1823 年，乐谱属公有领域。"),
    "1-005": dict(label="A大调小提琴奏鸣曲（弗兰克）", slug="A大调小提琴奏鸣曲弗兰克", genre="小提琴奏鸣曲", key="A 大调", movements="四乐章", collection="", difficulty="高级",
                  imslp="https://imslp.org/wiki/Violin_Sonata_(Franck,_C%C3%A9sar)", mutopia="",
                  body="弗兰克 A 大调小提琴奏鸣曲作于 1886 年，是法国浪漫主义室内乐名作；本站收录第一乐章。弗兰克卒于 1890 年，作品属公有领域。"),
    "1-006": dict(label="圣母颂（巴赫/古诺）", slug="圣母颂巴赫古诺", genre="小提琴与钢琴改编曲", key="", movements="单乐章", collection="", difficulty="初级—中级",
                  imslp="https://imslp.org/wiki/Ave_Maria_(Gounod,_Charles)", mutopia="https://www.mutopiaproject.org/cgibin/piece-info.cgi?id=2167",
                  body="古诺以巴赫《平均律键盘曲集》第一册 C 大调前奏曲 BWV 846 为伴奏写成的《圣母颂》。本站底本为 Heugel 1856 年版（Gallica），经 Mutopia #2167 转录；巴赫卒于 1750 年、古诺卒于 1893 年，属公有领域。"),
    "1-007": dict(label="沉思（选自《泰伊斯》）", slug="沉思泰伊斯", genre="歌剧间奏曲小提琴改编曲", key="", movements="单乐章", collection="", difficulty="中级",
                  imslp="https://imslp.org/wiki/Tha%C3%AFs_(Massenet,_Jules)", mutopia="",
                  body="《沉思》是马斯涅歌剧《泰伊斯》第二幕的间奏曲，本站收录马斯尼克（M. P. Marsick，卒于 1924 年）的小提琴与钢琴改编版。底本为 Heugel 1894 年版（IMSLP #935755）；马斯涅卒于 1912 年，属公有领域。"),
    "1-008": dict(label="G大调弦乐小夜曲 K. 525", slug="弦乐小夜曲K525", genre="弦乐小夜曲", key="G 大调", movements="四乐章", collection="", difficulty="中级",
                  imslp="https://imslp.org/wiki/Eine_kleine_Nachtmusik,_K.525_(Mozart,_Wolfgang_Amadeus)", mutopia="",
                  body="莫扎特 K. 525《一首小小夜曲》作于 1787 年，本站收录第一乐章第一小提琴声部。底本由 Mutopia 公有领域转录提供，并与 IMSLP #01776 全谱核对；莫扎特卒于 1791 年，属公有领域。"),
    "1-009": dict(label="D大调卡农（帕赫贝尔）", slug="D大调卡农帕赫贝尔", genre="室内乐卡农", key="D 大调", movements="单乐章", collection="", difficulty="初级—中级",
                  imslp="https://imslp.org/wiki/Canon_and_Gigue_in_D_major,_P.37_(Pachelbel,_Johann)", mutopia="https://www.mutopiaproject.org/cgibin/piece-info.cgi?id=2047",
                  body="帕赫贝尔 D 大调卡农为三把小提琴与通奏低音而作，本站收录第一小提琴声部。底本为 Mutopia #2047（CC BY 4.0），并与柏林手稿与 Seiffert 版核对；帕赫贝尔卒于 1706 年，属公有领域。"),
    "1-011": dict(label="天鹅（圣桑）", slug="天鹅圣桑", genre="小提琴（或长笛）与钢琴改编曲", key="", movements="单乐章", collection="《动物狂欢节》第 13 首", difficulty="中级",
                  imslp="https://imslp.org/wiki/Le_Carnaval_des_animaux_(Saint-Sa%C3%ABns,_Camille)", mutopia="",
                  body="《天鹅》是圣桑《动物狂欢节》第 13 首，本站采用 Durand & Schoenewerk 1888 年出版的小提琴或长笛改编版（IMSLP #27110）；圣桑卒于 1921 年，属公有领域。"),
    "1-012": dict(label="四季·春 RV 269", slug="四季春RV269", genre="小提琴协奏曲", key="E 大调", movements="三乐章", collection="四季 Op. 8", difficulty="中级—高级",
                  imslp="https://imslp.org/wiki/The_Four_Seasons,_Op.8_(Vivaldi,_Antonio)", mutopia="",
                  body="维瓦尔第《四季》之《春》RV 269，本站收录第一乐章。底本据 Le Cène 约 1725 年阿姆斯特丹版，经 Mutopia 转录（CC BY-SA 3.0）；维瓦尔第卒于 1741 年，属公有领域。"),
    "1-013": dict(label="四季·冬 RV 297", slug="四季冬RV297", genre="小提琴协奏曲", key="F 小调", movements="三乐章", collection="四季 Op. 8", difficulty="中级—高级",
                  imslp="https://imslp.org/wiki/The_Four_Seasons,_Op.8_(Vivaldi,_Antonio)", mutopia="",
                  body="维瓦尔第《四季》之《冬》RV 297，本站收录第二乐章广板。维瓦尔第卒于 1741 年，属公有领域。"),
}

LISTS = [
    dict(label="古典小提琴作曲家索引", slug="古典小提琴作曲家索引", desc="按时期列出本站收录与计划收录的古典小提琴作曲家。",
         intro="本列表汇总本站作曲家页与相关章节页，按巴洛克、古典、浪漫与近现代分期排列。",
         sections=[
             ("巴洛克", ["巴赫", "亨德尔", "维瓦尔第", "科雷利", "塔蒂尼", "帕赫贝尔"]),
             ("古典", ["莫扎特", "贝多芬", "克莱采尔", "费奥里洛"]),
             ("浪漫", ["帕格尼尼", "门德尔松", "勃拉姆斯", "柴可夫斯基", "德沃夏克", "维尼亚夫斯基", "萨拉萨蒂", "圣桑", "弗兰克", "马斯涅", "古诺", "沃尔法特", "开塞", "马扎斯", "罗德", "东特"]),
             ("浪漫/现代", ["舍夫契克"]),
         ]),
    dict(label="小提琴练习曲与教程目录", slug="小提琴练习曲与教程目录", desc="本站练习曲集与教程的导航列表。",
         intro="本列表汇总第二卷及第一卷中的练习曲集与教程页面，便于按难度查找。",
         sections=[
             ("初级—中级", ["沃尔法特 Op. 45 练习曲集", "开塞 Op. 20 练习曲集", "马扎斯 Op. 36 练习曲集"]),
             ("中级—高级", ["克莱采尔 42 首练习曲", "费奥里洛 36 首练习曲", "罗德 24 首随想曲", "东特 Op. 37 预备练习", "舍夫契克 Op. 1 学校"]),
         ]),
]


def write_page(slug, fm, body, summary):
    text = "---\n" + yaml.safe_dump(fm, allow_unicode=True, sort_keys=False) + "---\n\n" + body.strip() + "\n"
    p = subprocess.run([sys.executable, ADD, slug, "-", "--summary", summary, "--author", "butler", "--no-registry"],
                       input=text, text=True, cwd=ROOT, capture_output=True)
    if p.returncode != 0:
        print("FAIL", slug, p.returncode, p.stdout[-500:], p.stderr[-500:])
        return False
    return True


def main():
    ok = fail = 0
    # composer pages
    for c in COMPOSERS:
        body = [f"# {c['label']}", "", "## 生平", "", c["bio"], "", "## 小提琴作品", ""]
        for w in c["works"]:
            body.append(f"- {w}")
        if c["collected"]:
            body += ["", "本站已收录章节：" + "、".join(f"[[{x}]]" for x in c["collected"]) + "。"]
        body += ["", "## 版本与版权依据", "",
                 f"{c['label']}（{c['born']}–{c['died']}）卒于 {c['died']} 年，距 2026 年已超过 70 年，其乐谱本身属于公有领域；实际收录仍以 1931 年前出版的底本为准。",
                 "", "## 原版与机器可读谱源", ""]
        for l in c["links"]:
            body.append(f"- {l}")
        fm = dict(id=c["slug"], type="composer", label=c["label"], en_name=c["en_name"], aliases=c["aliases"],
                  tags=["作曲家", c["era"]], description=f"{c['label']}（{c['en_name']}，{c['born']}–{c['died']}）— 作曲家页，含小提琴作品、版权依据与谱源链接。",
                  nationality=c["nationality"], born=c["born"], died=c["died"], era=c["era"], license="公有领域")
        ok += write_page(c["slug"], fm, "\n".join(body), f"新增作曲家页：{c['label']}")
    # collections
    for c in COLLECTIONS:
        body = [f"# {c['label']}", "", "## 曲集概况", "",
                f"{c['en_name']}，编者 {c['teacher']}，{c['opus']}，{c['published']} 年前后出版，难度 {c['difficulty']}。", "",
                "## 曲目与收录", "", c["note"], ""]
        if c["collected"]:
            body.append(f"本站已收录：{c['collected']}。")
        body += ["", "## 版本与版权依据", "", c["note"], "", "## 原版与机器可读谱源", ""]
        for l in c["links"]:
            body.append(f"- {l}")
        fm = dict(id=c["slug"], type="collection", label=c["label"], en_name=c["en_name"], aliases=[],
                  tags=["曲集", "练习曲", "小提琴"], description=f"{c['label']}（{c['en_name']}）— 练习曲集页，含编者、收录与版权依据。",
                  teacher=c["teacher"], opus=c["opus"], instrument="小提琴", year=c["year"], published=c["published"],
                  genre="练习曲", difficulty=c["difficulty"], format="ABC / PDF", imslp=c["links"][0], license="公有领域")
        ok += write_page(c["slug"], fm, "\n".join(body), f"新增曲集页：{c['label']}")
    # work pages from volume-1 chapters (skip paganini existing)
    for v in PAGES.values():
        if v.get("type") != "chapter":
            continue
        pfx = v.get("pn_prefix", "")
        if pfx not in WORK_PAGES or v.get("work_id") == "paganini-caprice-24":
            continue
        w = WORK_PAGES[pfx]
        chapter_label = v["label"]
        body = [f"# {w['label']}", "", "## 作品概况", "",
                w["body"], "",
                "## 版本与出版", "",
                f"底本说明：{v['source']}。练习用谱见章节页 [[{chapter_label}]]（{pfx}-001）。", "",
                "## 原版链接", "",
                f"- IMSLP：{w['imslp']}"]
        if w["mutopia"]:
            body.append(f"- Mutopia：{w['mutopia']}")
        body += ["", "## 机器可读谱", "",
                 f"本站提供 ABC 格式乐谱 `{v['abc']}`，格式 {v.get('format','ABC')}，可直接导入 intune 练习（{pfx}-C001）。", "",
                 "## 版权说明", "", f"许可证：{v['license']}。{w['body']}"]
        fm = dict(id=w["slug"], type="work", label=w["label"], en_name=v["en_name"], aliases=[],
                  tags=["作品", w["genre"], "小提琴"], description=f"{w['label']}（{v['en_name']}）— 作品页，含版本、原版链接与可练习 ABC 谱。",
                  composer=v["composer"], opus=v.get("opus", ""), catalog="", year="", published="", genre=w["genre"],
                  instrument="小提琴", key=w["key"], movements=w["movements"], collection=w["collection"],
                  source=v["source"], format=v.get("format", "ABC"), abc=v["abc"], imslp=w["imslp"], mutopia=w["mutopia"],
                  license=v["license"], difficulty=w["difficulty"], work_id=v["work_id"])
        ok += write_page(w["slug"], fm, "\n".join(body), f"新增作品页：{w['label']}")
    # list pages
    for l in LISTS:
        body = [f"# {l['label']}", "", "## 分类说明", "", l["intro"], "", "## 条目", ""]
        for title, labels in l["sections"]:
            body += [f"### {title}", "", "、".join(f"[[{x}]]" for x in labels), ""]
        fm = dict(id=l["slug"], type="list", label=l["label"], aliases=[], tags=["列表", "目录"],
                  description=l["desc"])
        ok += write_page(l["slug"], fm, "\n".join(body), f"新增列表页：{l['label']}")
    print(f"created {ok}, failed {fail}")
    print(subprocess.run([sys.executable, os.path.expanduser("~/memex/wiki/scripts/build_registry.py"),
                          os.path.join(ROOT, "docs/wiki/pages")], cwd=ROOT, capture_output=True, text=True).stdout[-800:])


if __name__ == "__main__":
    main()
