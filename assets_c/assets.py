"""Kumpulan aset visual KopiTani Tycoon.

Semua objek digambar secara prosedural menggunakan Pycairo (tanpa PNG/JPG luar).
Koordinat fungsi bangunan/tanaman memakai titik kiri-atas, kecuali fungsi yang
secara eksplisit menerima titik tengah. Setiap fungsi menjaga state Cairo dengan
ctx.save() dan ctx.restore() agar aman dipanggil dari scene graph.

Tahap pohon: 0=tunas, 1=daun muda, 2=berbunga, 3=berbuah.
Kematangan buah: 0.0=hijau, 0.5=kuning/oranye, 1.0=merah.
"""
import math
import random

# Palet warna bersama agar tampilan konsisten.
COLORS = {
    "sky_top": (0.48, 0.76, 0.88), "sky_bottom": (0.82, 0.91, 0.88),
    "sun": (1.00, 0.96, 0.76), "hill_back": (0.61, 0.76, 0.69),
    "hill_mid": (0.43, 0.65, 0.49), "hill_front": (0.36, 0.57, 0.34),
    "grass": (0.39, 0.59, 0.28), "soil": (0.36, 0.22, 0.12),
    "soil_light": (0.53, 0.35, 0.20), "leaf_dark": (0.08, 0.34, 0.16),
    "leaf": (0.13, 0.48, 0.20), "leaf_light": (0.31, 0.64, 0.28),
    "wood": (0.38, 0.22, 0.12), "cream": (0.98, 0.91, 0.73),
    "red": (0.72, 0.12, 0.10), "gold": (0.94, 0.65, 0.13),
    "brown_ui": (0.34, 0.22, 0.13), "white": (1, 1, 1),
}


def _rgb(ctx, color):
    ctx.set_source_rgb(*color)


def _rounded(ctx, x, y, w, h, r):
    r = min(r, w / 2, h / 2)
    ctx.new_path()
    ctx.arc(x + w-r, y+r, r, -math.pi/2, 0)
    ctx.arc(x+w-r, y+h-r, r, 0, math.pi/2)
    ctx.arc(x+r, y+h-r, r, math.pi/2, math.pi)
    ctx.arc(x+r, y+r, r, math.pi, 3*math.pi/2)
    ctx.close_path()


def _ellipse(ctx, x, y, rx, ry, color):
    ctx.save(); ctx.translate(x, y); ctx.scale(rx, ry)
    ctx.arc(0, 0, 1, 0, math.tau); _rgb(ctx, color); ctx.fill(); ctx.restore()


def _line(ctx, x1, y1, x2, y2, color, width=1):
    ctx.set_source_rgb(*color); ctx.set_line_width(width)
    ctx.move_to(x1, y1); ctx.line_to(x2, y2); ctx.stroke()


def _text(ctx, x, y, value, size=12, color=(1,1,1), bold=True):
    ctx.select_font_face("Sans", 0, 1 if bold else 0)
    ctx.set_font_size(size); _rgb(ctx, color); ctx.move_to(x, y); ctx.show_text(str(value))


def draw_background(ctx, width=960, height=540):
    """Langit, matahari, awan, tiga lapis bukit, rumput dan jalan."""
    ctx.save()
    pat = __import__('cairo').LinearGradient(0, 0, 0, height)
    pat.add_color_stop_rgb(0, *COLORS['sky_top']); pat.add_color_stop_rgb(1, *COLORS['sky_bottom'])
    ctx.rectangle(0, 0, width, height); ctx.set_source(pat); ctx.fill()
    draw_sun(ctx, width*0.49, 78, 22)
    for x,y,s in [(75,48,1.0),(250,92,.8),(680,44,1.15),(890,87,.8)]: draw_cloud(ctx,x,y,s)
    # Bukit belakang, tengah, dan depan.
    for base, amp, color, phase in [(310,32,COLORS['hill_back'],0),(330,22,COLORS['hill_mid'],1.5),(350,14,COLORS['hill_front'],3.0)]:
        ctx.move_to(0, base)
        for x in range(0, width+1, 40):
            y = base - amp*math.sin((x/width)*math.pi*2 + phase) - amp*.25*math.sin(x/95+phase)
            ctx.line_to(x,y)
        ctx.line_to(width,height); ctx.line_to(0,height); ctx.close_path(); _rgb(ctx,color); ctx.fill()
    _rgb(ctx, COLORS['grass']); ctx.rectangle(0, 352, width, height-352); ctx.fill()
    _rounded(ctx, 0, 465, width, 15, 7); _rgb(ctx,(0.65,0.58,0.37)); ctx.fill()
    ctx.restore()


def draw_sun(ctx, x, y, radius=22):
    ctx.save()
    # halo lembut
    for i in range(5,0,-1):
        _ellipse(ctx,x,y,radius+i*7,radius+i*7,(1,.92,.55))
    _ellipse(ctx,x,y,radius,radius,COLORS['sun']); ctx.restore()


def draw_cloud(ctx, x, y, scale=1.0):
    ctx.save(); ctx.translate(x,y); ctx.scale(scale,scale)
    _ellipse(ctx,0,12,31,15,(.88,.92,.91)); _ellipse(ctx,-18,5,17,17,(.88,.92,.91)); _ellipse(ctx,4,-2,21,22,(.88,.92,.91)); _ellipse(ctx,25,7,18,17,(.88,.92,.91))
    _ellipse(ctx,0,8,31,15,(1,1,1)); _ellipse(ctx,-18,1,17,17,(1,1,1)); _ellipse(ctx,4,-6,21,22,(1,1,1)); _ellipse(ctx,25,3,18,17,(1,1,1))
    ctx.restore()


def draw_grass_tuft(ctx, x, y, scale=1.0):
    ctx.save(); ctx.translate(x,y); ctx.scale(scale,scale)
    for dx,dy in [(-8,-10),(-3,-15),(2,-12),(8,-9),(0,-18)]:
        _line(ctx,0,0,dx,dy,COLORS['leaf'],2)
    ctx.restore()


def draw_soil_plot(ctx, x, y, width=48, height=17, wet=False, fertilized=False):
    """Petak tanah. x,y adalah sudut kiri-atas."""
    ctx.save(); _rounded(ctx,x,y,width,height,5)
    _rgb(ctx,(0.25,.19,.12) if wet else COLORS['soil']); ctx.fill_preserve()
    ctx.set_source_rgb(.20,.14,.09); ctx.set_line_width(1); ctx.stroke()
    for i in range(5):
        px=x+6+i*(width-12)/4; _ellipse(ctx,px,y+5+(i%2)*5,1.3,1,(.65,.46,.27))
    if wet:
        _ellipse(ctx,x+width-8,y+4,3,1.5,(.35,.66,.78))
    if fertilized:
        for i in range(4): _ellipse(ctx,x+8+i*9,y+3,1.3,1.3,(.86,.76,.35))
    ctx.restore()


def draw_leaf(ctx, x, y, angle=0.0, size=12, color=None):
    """Daun elips runcing sederhana; x,y adalah pangkal daun."""
    ctx.save(); ctx.translate(x,y); ctx.rotate(angle); ctx.scale(size,size*.48)
    ctx.move_to(0,0); ctx.curve_to(.2,-.9,1.1,-.65,1.25,0); ctx.curve_to(1.0,.55,.25,.75,0,0)
    _rgb(ctx,color or COLORS['leaf']); ctx.fill()
    _line(ctx,.05,0,1.12,0,(.68,.82,.42),.07); ctx.restore()


def coffee_berry_color(ripeness=1.0):
    """Menghasilkan warna RGB buah dari hijau ke kuning lalu merah."""
    t=max(0.0,min(1.0,float(ripeness)))
    stops=[(0.0,(.20,.53,.13)),(.5,(.91,.66,.12)),(1.0,(.76,.08,.07))]
    for i in range(len(stops)-1):
        a,ca=stops[i]; b,cb=stops[i+1]
        if a <= t <= b:
            f=(t-a)/(b-a); return tuple(ca[j]+(cb[j]-ca[j])*f for j in range(3))
    return stops[-1][1]


def draw_coffee_berry(ctx, x, y, ripeness=1.0, size=4):
    ctx.save(); _ellipse(ctx,x,y,size,size*1.22,coffee_berry_color(ripeness))
    _line(ctx,x,y-size,x+1,y-size-2,(.18,.32,.12),1); ctx.restore()


def draw_coffee_flower(ctx, x, y, size=3.2):
    ctx.save()
    for a in range(5):
        ang=a*math.tau/5; _ellipse(ctx,x+math.cos(ang)*size*.8,y+math.sin(ang)*size*.8,size*.55,size*.55,(1,.97,.85))
    _ellipse(ctx,x,y,size*.35,size*.35,(.95,.76,.27)); ctx.restore()


def draw_coffee_tree(ctx, x, y, stage=3, ripeness=1.0, scale=1.0, seed=7):
    """Pohon kopi prosedural 4 tahap. x,y adalah titik tengah pangkal batang."""
    stage=max(0,min(3,int(stage))); rng=random.Random(seed)
    ctx.save(); ctx.translate(x,y); ctx.scale(scale,scale)
    if stage == 0:
        _line(ctx,0,0,0,-13,(.28,.18,.10),3)
        draw_leaf(ctx,0,-11,-.8,8,COLORS['leaf_light']); draw_leaf(ctx,0,-11,.4,8,COLORS['leaf'])
    else:
        trunk_h=[0,27,43,49][stage]
        _line(ctx,0,0,0,-trunk_h,(.34,.20,.11),5 if stage==3 else 4)
        branch_count=[0,2,4,6][stage]
        for i in range(branch_count):
            side=-1 if i%2==0 else 1
            level=trunk_h*(.40 + .09*(i//2))
            bx=side*(9 + (i//2)*3); by=-level
            _line(ctx,0,-level*.68,bx,by,(.34,.20,.11),2.2)
            draw_leaf(ctx,bx,by,side*.45,10,COLORS['leaf_dark'])
            draw_leaf(ctx,bx,by-2,side*-.35,9,COLORS['leaf_light'])
            draw_leaf(ctx,bx*.75,by-8,side*.75,9,COLORS['leaf'])
            if stage>=2 and i%2==0:
                draw_coffee_flower(ctx,bx+side*4,by+3,3)
            if stage==3:
                for j in range(2): draw_coffee_berry(ctx,bx+side*(3+j*4),by+7+j*2,ripeness,3.2)
        if stage>=2:
            for i in range(4): draw_coffee_flower(ctx,rng.uniform(-14,14),-trunk_h+rng.uniform(-8,8),2.7)
        if stage==3:
            for i in range(9): draw_coffee_berry(ctx,rng.uniform(-17,17),rng.uniform(-42,-19),ripeness,3.4)
    ctx.restore()


def draw_shrub(ctx, x, y, scale=1.0):
    ctx.save(); ctx.translate(x,y); ctx.scale(scale,scale)
    _ellipse(ctx,0,0,13,7,(.20,.40,.17)); _ellipse(ctx,-7,-5,8,7,COLORS['leaf']); _ellipse(ctx,2,-8,9,8,COLORS['leaf_light']); _ellipse(ctx,10,-4,8,7,COLORS['leaf_dark']); ctx.restore()


def draw_farmer(ctx, x, y, scale=1.0, watering=False):
    """Karakter petani dekoratif. x,y adalah titik tengah kaki."""
    ctx.save(); ctx.translate(x,y); ctx.scale(scale,scale)
    # kaki dan sepatu
    _line(ctx,-4,-12,-5,0,(.18,.23,.30),4); _line(ctx,4,-12,6,0,(.18,.23,.30),4)
    _ellipse(ctx,-7,0,5,2.5,(.22,.16,.12)); _ellipse(ctx,7,0,5,2.5,(.22,.16,.12))
    # badan, tangan, kepala
    _rounded(ctx,-9,-31,18,22,4); _rgb(ctx,(.20,.43,.70)); ctx.fill()
    _line(ctx,-8,-27,-15,-17,(.86,.62,.40),3); _line(ctx,8,-27,15,-20 if watering else -17,(.86,.62,.40),3)
    _ellipse(ctx,0,-39,7,8,(.88,.65,.43))
    _ellipse(ctx,0,-47,13,3,(.42,.25,.12)); _rounded(ctx,-8,-53,16,7,3); _rgb(ctx,(.70,.48,.20)); ctx.fill()
    if watering:
        _line(ctx,15,-20,22,-25,(.45,.50,.55),2); _line(ctx,22,-25,25,-21,(.45,.50,.55),2)
    ctx.restore()


def draw_house(ctx, x, y, scale=1.0):
    """Rumah petani dengan atap merah, pintu, jendela."""
    ctx.save(); ctx.translate(x,y); ctx.scale(scale,scale)
    _rounded(ctx,0,28,100,67,3); _rgb(ctx,(.96,.88,.69)); ctx.fill()
    ctx.move_to(-8,31); ctx.line_to(50,-5); ctx.line_to(108,31); ctx.close_path(); _rgb(ctx,(.58,.18,.13)); ctx.fill()
    _rounded(ctx,42,58,19,37,2); _rgb(ctx,(.39,.24,.15)); ctx.fill(); _ellipse(ctx,56,77,1.5,1.5,(.95,.75,.30))
    for wx in (12,70):
        _rounded(ctx,wx,45,19,20,2); _rgb(ctx,(.68,.85,.88)); ctx.fill(); _line(ctx,wx+9,45,wx+9,65,(1,1,1),2); _line(ctx,wx,55,wx+19,55,(1,1,1),2)
    ctx.restore()


def draw_coffee_sack(ctx, x, y, scale=1.0, fill_level=1.0):
    """Karung kopi; fill_level 0..1 mengatur tinggi isi yang terlihat."""
    ctx.save(); ctx.translate(x,y); ctx.scale(scale,scale)
    _rounded(ctx,0,8,28,35,5); _rgb(ctx,(.66,.48,.27)); ctx.fill_preserve(); ctx.set_source_rgb(.37,.25,.13); ctx.set_line_width(1.4); ctx.stroke()
    h=30*max(0,min(1,float(fill_level)))
    if h>0:
        _rounded(ctx,2,41-h,24,h,3); _rgb(ctx,(.30,.19,.10)); ctx.fill()
    _line(ctx,5,8,23,8,(.36,.24,.12),2); _line(ctx,7,14,7,37,(.80,.65,.42),.8); _line(ctx,21,14,21,37,(.80,.65,.42),.8)
    ctx.restore()


def draw_kiosk(ctx, x, y, scale=1.0):
    """Kios kopi kecil dengan kanopi merah-putih, menu, rak dan cangkir."""
    ctx.save(); ctx.translate(x,y); ctx.scale(scale,scale)
    # badan kios
    _rounded(ctx,0,30,112,72,3); _rgb(ctx,(.63,.40,.22)); ctx.fill()
    _rounded(ctx,7,49,98,43,2); _rgb(ctx,(.42,.27,.16)); ctx.fill()
    # meja depan
    ctx.rectangle(-5,91,122,8); _rgb(ctx,(.48,.29,.15)); ctx.fill()
    # kanopi bersegmen
    for i in range(8):
        xx=i*14
        ctx.move_to(xx,28); ctx.line_to(xx+14,28); ctx.line_to(xx+17,48); ctx.line_to(xx+2,48); ctx.close_path()
        _rgb(ctx,(.78,.10,.09) if i%2==0 else (1,.95,.83)); ctx.fill()
    # papan nama
    _rounded(ctx,25,4,62,20,3); _rgb(ctx,(.27,.16,.09)); ctx.fill(); _text(ctx,34,18,"KOPI",10,(1,.91,.70))
    # menu
    _rounded(ctx,12,54,33,30,2); _rgb(ctx,(.12,.19,.13)); ctx.fill(); _text(ctx,18,64,"MENU",6,(1,1,1)); _text(ctx,16,73,"Kopi",6,(1,.85,.55)); _text(ctx,16,81,"Rp 8k",6,(1,1,1))
    # rak dan toples
    _line(ctx,55,68,102,68,(.27,.16,.09),3)
    for xx in (61,77,93):
        _rounded(ctx,xx,55,10,12,2); _rgb(ctx,(.80,.65,.38)); ctx.fill(); _line(ctx,xx+2,54,xx+8,54,(.30,.20,.12),2)
    draw_steaming_cup(ctx,77,84,.42)
    ctx.restore()


def draw_steaming_cup(ctx, x, y, scale=1.0):
    ctx.save(); ctx.translate(x,y); ctx.scale(scale,scale)
    for dx in (-4,2,7):
        ctx.move_to(dx, -8); ctx.curve_to(dx-5,-14,dx+5,-16,dx,-21); ctx.set_source_rgb(.93,.93,.85); ctx.set_line_width(1.3); ctx.stroke()
    _rounded(ctx,-9,-9,18,13,3); _rgb(ctx,(.93,.88,.76)); ctx.fill()
    _ellipse(ctx,0,-9,9,2,(.31,.16,.08)); ctx.restore()


def draw_saldo_panel(ctx, x=15, y=14, saldo=0, label="Saldo"):
    ctx.save(); _rounded(ctx,x,y,162,36,18); _rgb(ctx,(.93,.68,.19)); ctx.fill_preserve(); ctx.set_source_rgb(.42,.28,.10); ctx.set_line_width(1); ctx.stroke()
    _text(ctx,x+14,y+14,label,10,(.25,.18,.10),False); _text(ctx,x+14,y+28,f"Rp {int(saldo):,}".replace(',','.'),13,(.20,.15,.10))
    ctx.restore()


def draw_date_panel(ctx, x=390, y=10, month="Juli", day=14):
    ctx.save(); _rounded(ctx,x,y,180,36,18); _rgb(ctx,COLORS['brown_ui']); ctx.fill_preserve(); ctx.set_source_rgb(.92,.62,.12); ctx.set_line_width(1.5); ctx.stroke()
    _text(ctx,x+39,y+23,f"{month}  •  Hari {day}",14,(1,.96,.88)); ctx.restore()


def draw_weather_panel(ctx, x=733, y=12, region="Jember", month="Juli", rainfall="contoh", temperature="contoh", source="DUMMY - bukan data nyata"):
    ctx.save(); _rounded(ctx,x,y,212,84,11); _rgb(ctx,(.99,.95,.86)); ctx.fill_preserve(); ctx.set_source_rgb(.39,.25,.14); ctx.set_line_width(1.2); ctx.stroke()
    _rounded(ctx,x,y,212,27,10); _rgb(ctx,(.34,.21,.12)); ctx.fill(); ctx.rectangle(x,y+15,212,12); ctx.fill()
    _text(ctx,x+11,y+18,f"{region} - {month}",12,(1,1,1))
    _text(ctx,x+11,y+42,"Curah hujan",11,(.40,.30,.22),False); _text(ctx,x+160,y+42,rainfall,11,(.25,.18,.12))
    _text(ctx,x+11,y+60,"Suhu",11,(.40,.30,.22),False); _text(ctx,x+160,y+60,temperature,11,(.25,.18,.12))
    _text(ctx,x+11,y+77,source,9,(.80,.05,.05)); ctx.restore()


def draw_zone_badge(ctx, x, y, number, label):
    ctx.save(); _rounded(ctx,x,y,74,21,11); _rgb(ctx,COLORS['brown_ui']); ctx.fill_preserve(); ctx.set_source_rgb(.88,.62,.18); ctx.set_line_width(1); ctx.stroke()
    _text(ctx,x+11,y+14,f"{number}  {label}",10,(1,.96,.86)); ctx.restore()


def draw_action_button(ctx, x, y, label, detail, color, width=150):
    ctx.save(); _rounded(ctx,x,y,width,35,18); _rgb(ctx,COLORS['brown_ui']); ctx.fill_preserve(); ctx.set_source_rgb(.91,.82,.61); ctx.set_line_width(1); ctx.stroke()
    _ellipse(ctx,x+18,y+17,12,12,color); ctx.set_source_rgb(1,1,1); ctx.set_line_width(1.5); ctx.arc(x+18,y+17,12,0,math.tau); ctx.stroke()
    _text(ctx,x+37,y+14,label,11,(1,1,1)); _text(ctx,x+37,y+27,detail,11,(.98,.80,.35)); ctx.restore()


def draw_tooltip(ctx, x, y, text="[Spasi] Siram"):
    ctx.save(); _rounded(ctx,x,y,88,23,11); _rgb(ctx,(1,.95,.83)); ctx.fill_preserve(); ctx.set_source_rgb(.42,.28,.14); ctx.set_line_width(1); ctx.stroke(); _text(ctx,x+8,y+15,text,10,(.24,.18,.12)); ctx.restore()


def draw_garden_row(ctx, x, y, stages=None, wet_indices=(), fertilized_indices=(), ripeness=1.0, spacing=52):
    """Contoh deret petak. Untuk kebun 3x3, panggil tiga kali pada y berbeda."""
    stages=stages or [0,1,2,3,3,2,1,3,2]
    for i,stage in enumerate(stages):
        px=x+i*spacing
        draw_soil_plot(ctx,px,y,48,17,i in wet_indices,i in fertilized_indices)
        if stage>0: draw_coffee_tree(ctx,px+24,y+2,stage,ripeness,.62,seed=100+i)


def draw_garden_grid(ctx, x, y, stages=None, wet_cells=(), fertilized_cells=(),
                     ripeness=1.0, cell_width=62, cell_height=70, tree_scale=0.72):
    """Menggambar kebun 3x3. x,y adalah sudut kiri-atas grid.

    stages berisi 9 angka (0-3) urut kiri-ke-kanan, atas-ke-bawah.
    wet_cells dan fertilized_cells berisi indeks 0-8.
    """
    stages = list(stages) if stages is not None else [0, 1, 2, 3, 3, 2, 1, 2, 3]
    if len(stages) != 9:
        raise ValueError("stages untuk kebun 3x3 harus berisi tepat 9 angka")
    for index, stage in enumerate(stages):
        row, col = divmod(index, 3)
        px = x + col * cell_width
        py = y + row * cell_height
        draw_soil_plot(ctx, px, py + cell_height - 17, 48, 17,
                       wet=index in wet_cells, fertilized=index in fertilized_cells)
        draw_coffee_tree(ctx, px + 24, py + cell_height - 16, stage,
                         ripeness, tree_scale, seed=300 + index)


def draw_ui_demo(ctx, saldo=0, month="Juli", day=14, region="Jember"):
    """Gambar panel UI contoh sesuai mockup. Nilai dapat diganti oleh Bagian A."""
    draw_saldo_panel(ctx,15,14,saldo)
    draw_date_panel(ctx,390,10,month,day)
    draw_weather_panel(ctx,733,12,region,month,"contoh","contoh")
    draw_action_button(ctx,170,496,"Siram","Air 80%",(.25,.60,.88),150)
    draw_action_button(ctx,335,496,"Pupuk","Stok 3",(.42,.66,.22),150)
    draw_action_button(ctx,500,496,"Panen","Ceri 12",(.78,.08,.10),150)
    draw_action_button(ctx,665,496,"Jual","Karung 4",(.95,.65,.12),150)


# Alias nama fungsi yang mudah dipanggil oleh kode tim.
gambar_daun = draw_leaf
gambar_buah_kopi = draw_coffee_berry
gambar_pohon_kopi = draw_coffee_tree
gambar_petak = draw_soil_plot
gambar_rumah = draw_house
gambar_kios = draw_kiosk
gambar_karung = draw_coffee_sack
