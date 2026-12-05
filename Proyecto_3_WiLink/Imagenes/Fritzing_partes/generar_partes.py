# -*- coding: utf-8 -*-
"""
Genera las partes de Fritzing (.fzpz) del Proyecto 3 WiLink:

  1. BRD4002A  Wireless Pro Kit Mainboard (placa base del kit FG25-PK6011A)
  2. BRD4270B  EFR32FG25 902-928 MHz +16 dBm Radio Board (FG25-RB4270B)
               -> se enchufa sobre los conectores P200/P201 del BRD4002A
  3. Silent Smart WS8858 Wi-SUN DB (EFR32FG25)  -> nodo

Uso:  python generar_partes.py
Salida: los .fzpz quedan en esta carpeta y los SVG sueltos en svg/.

Unidades: todos los SVG usan milesimas de pulgada (mils). La geometria del
BRD4002A sale del plano de montaje PCB4002A rev A04 (Top Assembly):
borde de la placa, J101/J102, P100 (EXP), P200/P201, P801, etc.
"""
import os
import math
import zipfile
import datetime
import xml.etree.ElementTree as ET

HERE = os.path.dirname(os.path.abspath(__file__))
FONT = "Droid Sans"
MONO = "Droid Sans Mono"
TODAY = datetime.date.today().isoformat()


# ==========================================================================
# utilidades SVG
# ==========================================================================
def svg_doc(x0, y0, w, h, body, defs=""):
    return (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        f'<svg xmlns="http://www.w3.org/2000/svg" version="1.2" baseProfile="tiny" '
        f'width="{w/1000:.4f}in" height="{h/1000:.4f}in" viewBox="{x0} {y0} {w} {h}">\n'
        f"<defs>{defs}</defs>\n{body}\n</svg>\n"
    )


def esc(s):
    return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def f1(v):
    return f"{v:.1f}".rstrip("0").rstrip(".")


def text(x, y, s, size=50, fill="#ffffff", anchor="middle", weight="normal",
         family=FONT, rot=None, extra=""):
    tr = f' transform="rotate({rot} {f1(x)} {f1(y)})"' if rot is not None else ""
    return (f'<text x="{f1(x)}" y="{f1(y)}" font-family="{family}" font-size="{size}" '
            f'fill="{fill}" text-anchor="{anchor}" font-weight="{weight}"{tr}{extra}>'
            f"{esc(s)}</text>")


def rect(x, y, w, h, fill, rx=0, stroke="none", sw=0, extra=""):
    return (f'<rect x="{f1(x)}" y="{f1(y)}" width="{f1(w)}" height="{f1(h)}" rx="{rx}" ry="{rx}" '
            f'fill="{fill}" stroke="{stroke}" stroke-width="{sw}"{extra}/>')


def rect2(x0, y0, x1, y1, fill, rx=0, stroke="none", sw=0, extra=""):
    return rect(min(x0, x1), min(y0, y1), abs(x1 - x0), abs(y1 - y0), fill, rx, stroke, sw, extra)


def circle(cx, cy, r, fill, stroke="none", sw=0, extra=""):
    return (f'<circle cx="{f1(cx)}" cy="{f1(cy)}" r="{f1(r)}" fill="{fill}" stroke="{stroke}" '
            f'stroke-width="{sw}"{extra}/>')


def line(x1, y1, x2, y2, stroke, sw, extra=""):
    return (f'<line x1="{f1(x1)}" y1="{f1(y1)}" x2="{f1(x2)}" y2="{f1(y2)}" stroke="{stroke}" '
            f'stroke-width="{sw}"{extra}/>')


def lin_grad(gid, c1, c2, vertical=True):
    x2, y2 = ("0", "1") if vertical else ("1", "0")
    return (f'<linearGradient id="{gid}" x1="0" y1="0" x2="{x2}" y2="{y2}">'
            f'<stop offset="0" stop-color="{c1}"/><stop offset="1" stop-color="{c2}"/>'
            f"</linearGradient>")


def rad_grad(gid, c1, c2):
    return (f'<radialGradient id="{gid}" cx="0.4" cy="0.35" r="0.7">'
            f'<stop offset="0" stop-color="{c1}"/><stop offset="1" stop-color="{c2}"/>'
            f"</radialGradient>")


def hexagon(cx, cy, r, fill, stroke, sw=10):
    pts = " ".join(f"{cx + r*math.cos(math.radians(60*i+30)):.1f},"
                   f"{cy + r*math.sin(math.radians(60*i+30)):.1f}" for i in range(6))
    return f'<polygon points="{pts}" fill="{fill}" stroke="{stroke}" stroke-width="{sw}"/>'


COMMON_DEFS = (
    lin_grad("gold", "#f3d48a", "#b8892c")
    + lin_grad("metal", "#eef0f2", "#9aa1a8")
    + lin_grad("metalH", "#f1f3f5", "#8d949b", vertical=False)
    + lin_grad("plastic", "#2e2e2e", "#0c0c0c")
    + lin_grad("copper", "#f0a35a", "#9a4f16", vertical=False)
    + rad_grad("btn", "#5b5f66", "#1b1d20")
    + rad_grad("cell", "#f4f6f8", "#9aa1a8")
)


def hole_pin(cid, x, y, square=False, r=37):
    """Agujero metalizado de 0,1" (conector hembra). cid=None -> solo dibujo."""
    idattr = f' id="{cid}pin"' if cid else ""
    if square:
        pad = rect(x - r, y - r, 2 * r, 2 * r, "url(#gold)", rx=6, extra=idattr)
    else:
        pad = circle(x, y, r, "url(#gold)", extra=idattr)
    return pad + circle(x, y, r * 0.54, "#0a0a0a") + circle(x - 4, y - 4, r * 0.54, "none", "#3a3a3a", 3)


def ic(x0, y0, x1, y1, label=None, leads=None, lab_size=None):
    """Circuito integrado decorativo. leads: None, 'qfn', 'so'."""
    w, h = x1 - x0, y1 - y0
    out = []
    if leads == "so":
        n = max(2, int(w / 40))
        for i in range(n):
            lx = x0 + (i + 0.5) * w / n - 7
            out.append(rect(lx, y0 - 18, 14, 22, "#c9ccd0") + rect(lx, y1 - 4, 14, 22, "#c9ccd0"))
    out.append(rect(x0, y0, w, h, "url(#icbody)", rx=6, stroke="#000000", sw=3))
    if leads == "qfn":
        n = max(2, int(w / 30))
        for i in range(n):
            o = (i + 0.5) * w / n
            out.append(rect(x0 + o - 5, y0 - 2, 10, 12, "#aeb3b8") + rect(x0 + o - 5, y1 - 10, 10, 12, "#aeb3b8"))
        n = max(2, int(h / 30))
        for i in range(n):
            o = (i + 0.5) * h / n
            out.append(rect(x0 - 2, y0 + o - 5, 12, 10, "#aeb3b8") + rect(x1 - 10, y0 + o - 5, 12, 10, "#aeb3b8"))
    out.append(circle(x0 + min(w, h) * 0.18, y0 + min(w, h) * 0.18, min(w, h) * 0.06, "#3c3c3c"))
    if label:
        fs = lab_size or max(18, min(w, h) * 0.22)
        out.append(text((x0 + x1) / 2, (y0 + y1) / 2 + fs * 0.35, label, round(fs), "#8d9399", "middle"))
    return "".join(out)


def passive(x, y, w=60, h=32, kind="c"):
    """Pasivo SMD (c = condensador, r = resistencia, l = inductor)."""
    body = {"c": "#c9a074", "r": "#1f1f1f", "l": "#3b3b3b"}[kind]
    out = rect(x, y, w, h, body, rx=3)
    if w >= h:
        out += rect(x, y, w * 0.18, h, "#d6d9dd") + rect(x + w * 0.82, y, w * 0.18, h, "#d6d9dd")
    else:
        out += rect(x, y, w, h * 0.18, "#d6d9dd") + rect(x, y + h * 0.82, w, h * 0.18, "#d6d9dd")
    return out


def tact_switch(cx, cy, size=190):
    s = size
    out = []
    for dx in (-1, 1):
        for dy in (-1, 1):
            out.append(rect(cx + dx * s * 0.5 - (12 if dx > 0 else 28), cy + dy * s * 0.32 - 14, 40, 28, "#c9ccd0"))
    out.append(rect(cx - s / 2, cy - s / 2, s, s, "url(#metal)", rx=14, stroke="#6b7177", sw=5))
    out.append(f'<ellipse cx="{f1(cx)}" cy="{f1(cy)}" rx="{f1(s*0.34)}" ry="{f1(s*0.27)}" fill="url(#btn)" stroke="#000" stroke-width="4"/>')
    return "".join(out)


# ==========================================================================
# utilidades de esquematico y PCB
# ==========================================================================
SCH_LINE = "#000000"


def sch_pin(cid, side, y, label, num, xl, xr, plen=200):
    out = []
    if side == "L":
        x_end, x_body = xl - plen, xl
        out.append(f'<line id="{cid}pin" x1="{x_end}" y1="{y}" x2="{x_body}" y2="{y}" '
                   f'stroke="{SCH_LINE}" stroke-width="10" stroke-linecap="round"/>')
        out.append(f'<rect id="{cid}terminal" x="{x_end-0.5}" y="{y-0.5}" width="1" height="1" fill="none"/>')
        out.append(text(x_body + 40, y + 21, label, 60, "#000000", "start"))
        out.append(text(x_end + 100, y - 18, num, 44, "#555555", "middle"))
    else:
        x_end, x_body = xr + plen, xr
        out.append(f'<line id="{cid}pin" x1="{x_body}" y1="{y}" x2="{x_end}" y2="{y}" '
                   f'stroke="{SCH_LINE}" stroke-width="10" stroke-linecap="round"/>')
        out.append(f'<rect id="{cid}terminal" x="{x_end-0.5}" y="{y-0.5}" width="1" height="1" fill="none"/>')
        out.append(text(x_body - 40, y + 21, label, 60, "#000000", "end"))
        out.append(text(x_end - 100, y - 18, num, 44, "#555555", "middle"))
    return "".join(out)


def sch_group_label(x, y, s, anchor):
    return text(x, y, s, 46, "#8a1c1c", anchor, "bold")


def sch_layout(left, right, pins, title, subtitle, XL, XR, extra_top=0):
    """left/right: listas de (clave, etiqueta) ; clave None = hueco, etiqueta None = titulo de grupo.
    pins: dict clave -> (cid, numero)"""
    Y0 = 400 + extra_top
    rows = max(len(left), len(right))
    BODY_TOP, BODY_BOT = 200, Y0 + 100 * (rows - 1) + 200
    s = [rect(XL, BODY_TOP, XR - XL, BODY_BOT - BODY_TOP, "#FFFFFF", stroke=SCH_LINE, sw=12),
         text((XL + XR) / 2, BODY_TOP - 40, title, 70, "#000", "middle", "bold"),
         text((XL + XR) / 2, BODY_BOT + 90, subtitle, 56, "#444", "middle")]

    def place(lst, side):
        y = Y0
        for key, lbl in lst:
            if key is None:
                y += 100
                continue
            if lbl is None:
                s.append(sch_group_label(XL + 40 if side == "L" else XR - 40, y + 15, key,
                                         "start" if side == "L" else "end"))
                y += 100
                continue
            cid, num = pins[key]
            s.append(sch_pin(cid, side, y, lbl, num, XL, XR))
            y += 100
    place(left, "L")
    place(right, "R")
    return s, BODY_TOP, BODY_BOT


def pcb_tht(cid, x, y, square=False, r_out=40, r_hole=20):
    ring = r_out - r_hole
    rm = (r_out + r_hole) / 2
    idattr = f' id="{cid}pin"' if cid else ""
    if square:
        return (f'<rect{idattr} x="{f1(x - rm)}" y="{f1(y - rm)}" width="{f1(2*rm)}" height="{f1(2*rm)}" '
                f'fill="none" stroke="#F7BD13" stroke-width="{ring}"/>')
    return (f'<circle{idattr} cx="{f1(x)}" cy="{f1(y)}" r="{f1(rm)}" fill="none" '
            f'stroke="#F7BD13" stroke-width="{ring}"/>')


def hidden(cid, x, y, terminal=False):
    """Elemento invisible para conectores 'hybrid' (presentes pero ocultos en una vista)."""
    s = f'<rect id="{cid}pin" x="{f1(x)}" y="{f1(y)}" width="10" height="10" fill="none" stroke="none"/>'
    if terminal:
        s += f'<rect id="{cid}terminal" x="{f1(x)}" y="{f1(y)}" width="1" height="1" fill="none"/>'
    return s


# ==========================================================================
# fzp y empaquetado
# ==========================================================================
def fzp(module_id, title, label, family, props, description, tags, files, connectors, buses=None):
    """connectors: dicts {id, name, desc, type, sch_hybrid, pcb_hybrid}"""
    p = "".join(f'<property name="{esc(k)}">{esc(v)}</property>' for k, v in props.items())
    t = "".join(f"<tag>{esc(x)}</tag>" for x in tags)
    cons = []
    for c in connectors:
        cid = c["id"]
        if c.get("sch_hybrid"):
            sch = f'<schematicView><p layer="schematic" svgId="{cid}pin" hybrid="yes"/></schematicView>'
        else:
            sch = f'<schematicView><p layer="schematic" svgId="{cid}pin" terminalId="{cid}terminal"/></schematicView>'
        hy = ' hybrid="yes"' if c.get("pcb_hybrid") else ""
        pcb = (f'<pcbView><p layer="copper0" svgId="{cid}pin"{hy}/>'
               f'<p layer="copper1" svgId="{cid}pin"{hy}/></pcbView>')
        cons.append(
            f'  <connector id="{cid}" name="{esc(c["name"])}" type="{c.get("type", "female")}">\n'
            f'   <description>{esc(c["desc"])}</description>\n'
            f'   <views><breadboardView><p layer="breadboard" svgId="{cid}pin"/></breadboardView>'
            f"{sch}{pcb}</views>\n  </connector>\n")
    bus_xml = ""
    if buses:
        bl = []
        for bid, members in buses.items():
            m = "".join(f'<nodeMember connectorId="{x}"/>' for x in members)
            bl.append(f'  <bus id="{bid}">{m}</bus>\n')
        bus_xml = " <buses>\n" + "".join(bl) + " </buses>\n"
    return f"""<?xml version="1.0" encoding="UTF-8"?>
<module fritzingVersion="0.9.6" moduleId="{module_id}">
 <version>2</version>
 <author>Proyecto 3 WiLink (Romero, Tovar, Vargas)</author>
 <title>{esc(title)}</title>
 <label>{label}</label>
 <date>{TODAY}</date>
 <tags>{t}</tags>
 <properties><property name="family">{esc(family)}</property>{p}</properties>
 <description>{esc(description)}</description>
 <views>
  <iconView><layers image="icon/{files['icon']}"><layer layerId="icon"/></layers></iconView>
  <breadboardView><layers image="breadboard/{files['bb']}"><layer layerId="breadboard"/></layers></breadboardView>
  <schematicView><layers image="schematic/{files['sch']}"><layer layerId="schematic"/></layers></schematicView>
  <pcbView><layers image="pcb/{files['pcb']}"><layer layerId="copper0"/><layer layerId="silkscreen"/><layer layerId="copper1"/></layers></pcbView>
 </views>
 <connectors>
{''.join(cons)} </connectors>
{bus_xml}</module>
"""


def build_fzpz(out_name, module_id, fzp_text, svgs):
    path = os.path.join(HERE, out_name)
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr(f"part.{module_id}.fzp", fzp_text)
        for view, (fname, content) in svgs.items():
            z.writestr(f"svg.{view}.{fname}", content)
    prev = os.path.join(HERE, "svg")
    os.makedirs(prev, exist_ok=True)
    for view, (fname, content) in svgs.items():
        with open(os.path.join(prev, f"{view}_{fname}"), "w", encoding="utf-8") as f:
            f.write(content)
    return path


def files_for(base):
    return {"icon": f"{base}_icon.svg", "bb": f"{base}_breadboard.svg",
            "sch": f"{base}_schematic.svg", "pcb": f"{base}_pcb.svg"}


# ==========================================================================
# Geometria del BRD4002A (plano PCB4002A A04, coordenadas de pagina en pt)
# ==========================================================================
PT = 13.49                    # mils por punto del plano (100 mils = 7,413 pt)
OX, OY = 278.68, 171.80       # esquina superior izquierda de la placa en el plano
MB_W, MB_H = 4922, 2360       # tamano de la placa (125 x 60 mm)


def pg(x, y):
    return ((x - OX) * PT, (y - OY) * PT)


def t5(px, py):   # recorte general (zoom 5, origen 270,160)
    return pg(270 + px / 5, 160 + py / 5)


def c14(px, py):  # recorte P200/P201 (zoom 14, origen 505,168)
    return pg(505 + px / 14, 168 + py / 14)


def r14(px, py):  # recorte borde derecho (zoom 14, origen 590,168)
    return pg(590 + px / 14, 168 + py / 14)


def b12(px, py):  # recorte inferior derecho (zoom 12, origen 490,300)
    return pg(490 + px / 12, 300 + py / 12)


def box(fn, a, b, c, d):
    x0, y0 = fn(a, b)
    x1, y1 = fn(c, d)
    return x0, y0, x1, y1


def g100(v):
    """Redondea a la rejilla de 0,1": Fritzing ajusta las partes a esa cuadricula usando un pin
    como referencia, asi que todos los pines deben caer en la misma rejilla para que la radio
    board encaje exacta sobre la placa base."""
    return round(v / 100) * 100


# Conectores que comparten placa base y radio board (pin 1 de cada uno sobre la rejilla de 0,1")
RB_COLS = [g100(c14(143, 0)[0]) + 50 * k for k in range(20)]    # 20 columnas, paso 1,27 mm
P200_ROWS = (g100(c14(0, 280)[1]) - 50, g100(c14(0, 280)[1]))     # (fila superior, fila inferior)
P201_ROWS = (P200_ROWS[0] + 950, P200_ROWS[1] + 950)  # separacion real ~943 mils


def rb_pin_xy(conn, n):
    """Pin n (1..40) de P200/P201: pin 1 abajo a la izquierda (marca del plano),
    impares en la fila inferior y pares en la superior."""
    rows = P200_ROWS if conn == "P200" else P201_ROWS
    col = (n - 1) // 2
    y = rows[1] if n % 2 else rows[0]
    return RB_COLS[col], y


# Posicion de la radio board sobre la placa base (en mils de la placa base)
RB_X0, RB_Y0, RB_W, RB_H = 3040, -560, 1250, 1890

# EXP header con la BRD4270B (UG536, tabla 3.1): (funcion, etiqueta corta, descripcion)
EXP_NAMES = {
    1: ("GND", "GND", "Tierra"),
    2: ("VMCU", "VMCU", "Dominio de tension de los GPIO del EFR32 (medido por el AEM)"),
    3: ("EXP3", "PA10", "PA10 - GPIO, compartido con VCOM_CTS"),
    4: ("EXP4", "PC0 MOSI", "PC0 - SPI_MOSI (USART1_TX), compartido con FLASH_MOSI y DISP_SI"),
    5: ("EXP5", "PA0", "PA0 - GPIO, compartido con VCOM_RTS"),
    6: ("EXP6", "PC1 MISO", "PC1 - SPI_MISO (USART1_RX), compartido con FLASH_MISO"),
    7: ("EXP7", "PA5", "PA5 - GPIO"),
    8: ("EXP8", "PC2 SCLK", "PC2 - SPI_SCLK (USART1_CLK), compartido con FLASH_SCLK y DISP_SCLK"),
    9: ("EXP9", "NC", "No conectado con la BRD4270B"),
    10: ("EXP10", "PB4 CS", "PB4 - SPI_CS (USART1_CS)"),
    11: ("EXP11", "PA6", "PA6 - GPIO"),
    12: ("EXP12", "PA8 TX", "PA8 - UART_TX (USART0_TX), compartido con VCOM_TX"),
    13: ("EXP13", "PA7", "PA7 - GPIO"),
    14: ("EXP14", "PA9 RX", "PA9 - UART_RX (USART0_RX), compartido con VCOM_RX"),
    15: ("EXP15", "PB2 SCL", "PB2 - I2C_SCL (I2C0_SCL), compartido con SENSOR_I2C_SCL"),
    16: ("EXP16", "PB3 SDA", "PB3 - I2C_SDA (I2C0_SDA), compartido con SENSOR_I2C_SDA"),
    17: ("BOARD_ID_SCL", "ID_SCL", "Reservado: identificacion de placas de expansion (controlador de placa)"),
    18: ("5V", "5V", "5 V del USB de la placa"),
    19: ("BOARD_ID_SDA", "ID_SDA", "Reservado: identificacion de placas de expansion (controlador de placa)"),
    20: ("3V3", "3V3", "3,3 V del controlador de placa"),
}
# Mini Simplicity P801 (UG536, tabla 3.5)
DBG_NAMES = {1: "VMCU", 2: "GND", 3: "RST", 4: "VCOM_RX", 5: "VCOM_TX", 6: "SWO",
             7: "SWDIO", 8: "SWCLK", 9: "PTI_FRAME", 10: "PTI_DATA"}

# Pads de breakout J101/J102 del BRD4002A con la BRD4270B (UG536, figuras 3.1 y 3.3).
# Pin 1 abajo a la izquierda, pin 2 encima; impares en la fila inferior.
# (serigrafia del pad, pin del EFR32, funcion en el kit)
_J101 = [("VMCU", "", ""), ("VMCU", "", ""), ("GND", "", ""), ("GND", "", ""),
         ("F0", "PA2", "DBG_TMS_SWDIO"), ("F1", "PA1", "DBG_TCK_SWCLK"),
         ("F2", "PA3", "DBG_TDO_SWO / TRACED0"), ("F3", "PA4", "DBG_TDI / TRACECLK"),
         ("F4", "", "DBG_RESET (RESETn)"), ("F5", "PA11", "VCOM_ENABLE"),
         ("F6", "PA8", "VCOM_TX / EXP12"), ("F7", "PA9", "VCOM_RX / EXP14"),
         ("F8", "PA10", "VCOM_CTS / EXP3"), ("F9", "PA0", "VCOM_RTS / EXP5"),
         ("F10", "PC6", "UIF_LED0"), ("F11", "PC7", "UIF_LED1"),
         ("F12", "PB0", "UIF_BUTTON0"), ("F13", "PB1", "UIF_BUTTON1"),
         ("P14", "PA4", "DBG_TDI / TRACECLK"), ("P15", "PA11", "VCOM_ENABLE"),
         ("P16", "PA3", "DBG_TDO_SWO / TRACED0"), ("P17", "PB0", "UIF_BUTTON0"),
         ("P18", "PA2", "DBG_TMS_SWDIO"), ("P19", "", "NC"),
         ("P20", "PA1", "DBG_TCK_SWCLK"), ("P21", "PB1", "UIF_BUTTON1"),
         ("P22", "", "NC"), ("P23", "PB5", "DISP_ENABLE"),
         ("GND", "", ""), ("GND", "", ""), ("VRF", "", ""), ("VRF", "", "")]
_J102 = [("5V", "", ""), ("5V", "", ""), ("GND", "", ""), ("GND", "", ""),
         ("P24", "PD4", "PTI_SYNC"), ("P25", "PD3", "PTI_DATA"),
         ("P26", "PC7", "UIF_LED1"), ("P27", "PC6", "UIF_LED0"),
         ("P28", "", "NC"), ("P29", "PC8", "DISP_EXTCOMIN"),
         ("P30", "", "NC"), ("P31", "PD5", "DISP_SCS"),
         ("P32", "", "NC"), ("P33", "PC5", "DISP_SCLK"),
         ("P34", "", "NC"), ("P35", "PC4", "DISP_SI"),
         ("P36", "", "NC"), ("P37", "", "NC"), ("P38", "", "NC"), ("P39", "", "NC"),
         ("P40", "", "NC"), ("P41", "PA4", "DBG_TDI / TRACECLK"),
         ("P42", "PA3", "DBG_TDO_SWO / TRACED0"), ("P43", "PA5", "TRACED1 / EXP7"),
         ("P44", "PA6", "TRACED2 / EXP11"), ("P45", "PA7", "TRACED3 / EXP13"),
         ("F19", "PD4", "PTI_SYNC"), ("F20", "PD3", "PTI_DATA"),
         ("GND", "", ""), ("GND", "", ""), ("3V3", "", ""), ("3V3", "", "")]
_SHORT = {"DBG_TMS_SWDIO": "SWDIO", "DBG_TCK_SWCLK": "SWCLK", "DBG_TDO_SWO / TRACED0": "SWO",
          "DBG_TDI / TRACECLK": "TDI", "DBG_RESET (RESETn)": "RESET", "VCOM_ENABLE": "VCOM_EN",
          "VCOM_TX / EXP12": "VCOM_TX", "VCOM_RX / EXP14": "VCOM_RX", "VCOM_CTS / EXP3": "VCOM_CTS",
          "VCOM_RTS / EXP5": "VCOM_RTS", "UIF_LED0": "LED0", "UIF_LED1": "LED1",
          "UIF_BUTTON0": "BTN0", "UIF_BUTTON1": "BTN1", "DISP_ENABLE": "DISP_EN",
          "TRACED1 / EXP7": "TRACED1", "TRACED2 / EXP11": "TRACED2", "TRACED3 / EXP13": "TRACED3"}
PAD_COLORS = {"VMCU": "#ff6b6b", "VRF": "#ff6b6b", "5V": "#ff6b6b", "3V3": "#ff6b6b",
              "GND": "#c8c8c8"}
# BREAKOUT[(hdr, n)] = (serigrafia, nombre del conector, descripcion)
BREAKOUT = {}
for _hdr, _lst in (("J101", _J101), ("J102", _J102)):
    for _n, (_pad, _pin, _fn) in enumerate(_lst, 1):
        _short = " ".join(dict.fromkeys(x for x in (_pad, _pin, _SHORT.get(_fn, _fn)) if x))
        _desc = f"{_hdr} pin {_n}, pad {_pad}" + (f" - {_pin}" if _pin else "") + (f" - {_fn}" if _fn else "")
        BREAKOUT[(_hdr, _n)] = (_pad, f"{_hdr}-{_n} {_short}", _desc)

J_COLS = [g100(pg(369.0, 0)[0]) + 100 * k for k in range(16)]
J102_ROWS = (g100(t5(0, 143)[1]) - 100, g100(t5(0, 143)[1]))    # (pares arriba, impares abajo)
J101_ROWS = (g100(t5(0, 888)[1]) - 100, g100(t5(0, 888)[1]))    # (pares arriba, impares abajo)


def j_pin_xy(hdr, n):
    rows = J102_ROWS if hdr == "J102" else J101_ROWS
    col = (n - 1) // 2
    return J_COLS[col], (rows[1] if n % 2 else rows[0])


EXP_HOLE_X = {0: 4500, 1: 4600}   # 0 = pines pares (lejos del borde), 1 = impares


def exp_xy(n):
    row = (n - 1) // 2
    return EXP_HOLE_X[n % 2], 1600 - 100 * row


def dbg_xy(n):  # P801 (Mini Simplicity), paso 50 mils, pin 1 abajo a la izquierda
    col = (n - 1) // 2
    return 4650 + 50 * col, (2200 if n % 2 else 2150)


# ==========================================================================
# 1) BRD4002A Wireless Pro Kit Mainboard
# ==========================================================================
def mb_buses(conns):
    """Redes de alimentacion que la placa une por dentro."""
    nets = {"GND": [], "VMCU": [], "VRF": [], "5V": [], "3V3": []}
    for c in conns:
        nm = c["name"]
        parts = nm.split(" ")
        if len(parts) == 2 and parts[1] in nets and (nm.startswith(("J101-", "J102-", "EXP", "P801-"))):
            nets[parts[1]].append(c["id"])
    return {k: v for k, v in nets.items() if len(v) > 1}


def mainboard():
    mid = "WiLink_SiLabs_BRD4002A_ProKitMainboard_v5"
    files = files_for("wilink_brd4002a")
    defs = (COMMON_DEFS
            + lin_grad("mb", "#25282d", "#121417")
            + lin_grad("icbody", "#2a2a2a", "#141414")
            + lin_grad("lcd", "#d9ddd2", "#aeb5a8")
            + lin_grad("fpc", "#e0a040", "#b87418"))
    b = []
    conns = []
    idx = [0]

    def new(name, desc, **kw):
        cid = f"connector{idx[0]}"
        idx[0] += 1
        d = {"id": cid, "name": name, "desc": desc}
        d.update(kw)
        conns.append(d)
        return cid

    # ---------- placa ----------
    b.append(rect(0, 0, MB_W, MB_H, "url(#mb)", rx=47, stroke="#3d4147", sw=10))

    # ---------- porta pila CR2032 (P700) ----------
    cx, cy = t5(150, 745)
    b.append(circle(cx, cy, 425, "#1a1a1a", "#3a3a3a", 8))
    b.append(circle(cx, cy, 390, "url(#cell)", "#7d848b", 6))
    b.append(circle(cx, cy, 300, "none", "#b8bec4", 4))
    b.append(text(cx + 20, cy - 40, "+", 120, "#6b7177", "middle", "bold"))
    b.append(text(cx + 20, cy + 70, "CR2032", 64, "#6b7177", "middle", "bold"))
    for py in (663, 825):
        x, y = t5(183, py)
        b.append(rect(x - 130, y - 60, 260, 120, "url(#metal)", rx=20, stroke="#7d848b", sw=4))
    b.append(text(cx + 330, cy + 330, "P700", 40, "#ffffff", "start"))

    # ---------- Ethernet P1 ----------
    x0, y0, x1, y1 = box(t5, 25, 82, 335, 315)
    b.append(rect2(x0 - 20, y0, x1, y1, "url(#metalH)", rx=14, stroke="#7a8188", sw=8))
    for k in range(6):
        yy = y0 + 70 + k * (y1 - y0 - 140) / 5
        b.append(line(x0 + 240, yy, x1 - 40, yy, "#a7adb3", 8))
    b.append(rect2(x0 - 20, y0 + 70, x0 + 180, y1 - 70, "#141414", rx=8))
    b.append(rect2(x0 - 20, y0 + 180, x0 + 80, y1 - 180, "#050505", rx=6))
    b.append(rect2(x0 - 20, y0 + 25, x0 + 70, y0 + 60, "#f0b400", rx=4))
    b.append(rect2(x0 - 20, y1 - 60, x0 + 70, y1 - 25, "#38c24a", rx=4))
    b.append(text((x0 + x1) / 2 + 120, y1 - 20, "ETHERNET", 44, "#5c636a", "middle", "bold"))
    eth = new("ETHERNET", "P1 - Puerto Ethernet RJ45 del depurador (J-Link y AEM por red)", pcb_hybrid=True)
    b.append(rect(g100(x0) - 15, g100((y0 + y1) / 2) - 15, 30, 30, "#050505", extra=f' id="{eth}pin"'))
    b.append(text(x1 + 20, y0 + 60, "P1", 40, "#ffffff", "start"))

    # ---------- USB-C J302 ----------
    x0, y0, x1, y1 = box(t5, 42, 400, 160, 530)
    b.append(rect2(x0 - 40, y0 + 20, x1, y1 - 20, "url(#metalH)", rx=40, stroke="#7a8188", sw=6))
    b.append(rect2(x0 - 40, y0 + 95, x0 + 70, y1 - 95, "#111111", rx=40))
    b.append(rect2(x0 - 30, y0 + 155, x0 + 40, y1 - 155, "#6b6f74", rx=6))
    usb = new("USB", "J302 - USB-C del depurador J-Link: programacion, VCOM y Energy Monitor", pcb_hybrid=True)
    b.append(rect(g100(x0 - 20) - 15, g100((y0 + y1) / 2) - 15, 30, 30, "#111111", extra=f' id="{usb}pin"'))
    b.append(text(x0 + 10, y1 + 60, "J302 USB", 40, "#ffffff", "start"))

    # ---------- agujeros ----------
    for (hx, hy, r) in ((*t5(270, 365), 55), (*r14(218, 2378), 62)):
        b.append(circle(hx, hy, r, "#0b0c0e", "url(#gold)", 16))
    hx, hy = r14(218, 175)
    b.append(circle(hx, hy, 100, "url(#metal)", "#7d848b", 6))
    b.append(circle(hx, hy, 58, "url(#cell)", "#6b7177", 5))
    b.append(text(hx, hy + 22, "+", 66, "#6b7177", "middle", "bold"))

    # ---------- SEGGER ----------
    x0, y0, x1, y1 = box(t5, 360, 305, 505, 380)
    b.append(rect2(x0, y0, x1, y1, "#0b0b0b", rx=12, stroke="#ffffff", sw=8))
    b.append(f'<polyline points="{f1(x0+30)},{f1(y0+30)} {f1(x0+95)},{f1((y0+y1)/2)} {f1(x0+30)},{f1(y1-30)}" '
             f'fill="none" stroke="#ffffff" stroke-width="16"/>')
    b.append(f'<polyline points="{f1(x0+70)},{f1(y0+30)} {f1(x0+135)},{f1((y0+y1)/2)} {f1(x0+70)},{f1(y1-30)}" '
             f'fill="none" stroke="#ffffff" stroke-width="16"/>')
    b.append(text(x0 + 268, y1 - 48, "SEGGER", 54, "#ffffff", "middle", "bold"))

    # ---------- IC y pasivos decorativos (zona del depurador) ----------
    for (a, c_, d, e, lab, ld) in (
            (418, 182, 470, 228, "U3", "qfn"), (250, 410, 310, 470, "U600", "qfn"),
            (342, 428, 385, 470, "U730", "qfn"), (475, 440, 515, 465, "U704", "so"),
            (530, 440, 552, 480, None, "so"), (488, 380, 512, 410, None, "so"),
            (395, 392, 420, 418, None, "so"), (395, 435, 420, 462, None, "so"),
            (395, 470, 420, 496, None, "so"), (310, 545, 352, 575, "U1000", "qfn"),
            (405, 535, 447, 565, "U703", "so"), (1050, 245, 1095, 290, "U715", "qfn"),
            (1135, 330, 1178, 365, "U716", "qfn"), (1135, 395, 1178, 428, "U717", "qfn"),
            (1120, 245, 1150, 280, None, "qfn"), (980, 455, 1015, 482, "U101", "qfn"),
            (1065, 455, 1100, 482, "U100", "qfn"), (1068, 512, 1095, 540, None, "qfn"),
            (1012, 330, 1040, 358, None, "qfn"), (1012, 368, 1040, 392, None, "qfn"),
            (1012, 396, 1040, 420, None, "qfn"), (985, 240, 1012, 262, None, "qfn"),
            (465, 585, 500, 615, None, "qfn"), (535, 585, 565, 615, None, "qfn")):
        x0, y0, x1, y1 = box(t5, a, c_, d, e)
        b.append(ic(x0, y0, x1, y1, lab, ld))
    for (a, c_, kind) in ((490, 492, "r"), (490, 522, "r"), (490, 552, "r")):
        x, y = t5(a, c_)
        b.append(passive(x, y, 120, 55, kind))
    for (a, c_) in ((185, 487), (235, 540)):
        x, y = t5(a, c_)
        b.append(passive(x, y, 75, 50, "l"))
    for (a, c_, w, h) in ((300, 688, 130, 140),):
        x, y = t5(a, c_)
        b.append(rect(x, y, w, h, "#d6a640", rx=8) + rect(x, y, w, 30, "#8a6a20", rx=4))
    pts = ((230, 395), (240, 470), (180, 410), (330, 400), (350, 505), (440, 470), (460, 500),
           (470, 360), (520, 340), (545, 345), (430, 600), (600, 560), (590, 520), (1000, 290),
           (1045, 300), (1100, 300), (1110, 340), (1180, 455), (1110, 505), (1000, 505), (960, 420),
           (520, 260), (555, 270), (380, 170), (395, 140), (440, 150), (500, 215), (530, 210))
    for k, (a, c_) in enumerate(pts):
        x, y = t5(a, c_)
        b.append(passive(x, y, 42 if k % 2 else 26, 26 if k % 2 else 42, "c" if k % 3 else "r"))

    # ---------- LCD (memory LCD 128x128) ----------
    x0, y0, x1, y1 = box(t5, 580, 195, 968, 637)
    fx0, fy0, fx1, fy1 = box(t5, 705, 632, 850, 660)
    b.append(rect2(fx0, fy0 - 40, fx1, fy1 + 30, "url(#fpc)", rx=6))
    for k in range(9):
        xx = fx0 + 40 + k * (fx1 - fx0 - 80) / 8
        b.append(line(xx, fy0, xx, fy1 + 25, "#f7d08a", 8))
    b.append(rect2(x0, y0, x1, y1, "#33373c", rx=14, stroke="#1b1d20", sw=8))
    b.append(rect2(x0 + 25, y0 + 25, x1 - 25, y1 - 90, "#4a4f55", rx=8))
    cxl, cyl = (x0 + x1) / 2, (y0 + y1 - 65) / 2
    a = 880
    b.append(rect(cxl - a / 2, cyl - a / 2, a, a, "url(#lcd)", rx=4))
    b.append(text(cxl, cyl - 120, "WiLink", 150, "#2a2f27", "middle", "bold", family=MONO))
    b.append(text(cxl, cyl + 40, "Wi-SUN 915 MHz", 74, "#2a2f27", "middle", family=MONO))
    b.append(text(cxl, cyl + 170, "Border Router", 66, "#3e463a", "middle", family=MONO))
    b.append(text(cxl, cyl + 290, "EFR32FG25", 60, "#3e463a", "middle", family=MONO))

    # ---------- botones, joystick, LEDs ----------
    for (px, lab) in ((620, "SW101"), (935, "SW100")):
        x, y = t5(px, 738)
        b.append(tact_switch(x, y, 190))
        b.append(text(x, y - 125, lab, 38, "#ffffff", "middle"))
    jx, jy = t5(775, 740)
    b.append(f'<g transform="rotate(30 {f1(jx)} {f1(jy)})">'
             + rect(jx - 200, jy - 200, 400, 400, "#1a1a1a", rx=40, stroke="#4a4e54", sw=8) + "</g>")
    b.append(circle(jx, jy, 165, "url(#metal)", "#6b7177", 5))
    b.append(circle(jx, jy, 110, "url(#btn)", "#000", 4))
    b.append(text(jx + 210, jy - 190, "SW105", 38, "#ffffff", "start"))
    for (px, lab) in ((1006, "LED101"), (1076, "LED100")):
        x, y = t5(px, 622)
        b.append(rect(x - 22, y - 35, 44, 70, "#f4f1e6", rx=6, stroke="#b9b29a", sw=3))
        b.append(text(x + 45, y + 60, lab, 30, "#ffffff", "start", rot=-90))

    # ---------- interruptor de alimentacion SW700, P6, ST1 ----------
    x0, y0, x1, y1 = box(t5, 275, 840, 465, 895)
    for k in range(4):
        xx = x0 + 40 + k * (x1 - x0 - 80) / 3
        b.append(rect(xx - 20, y0 - 60, 40, 60, "#c9ccd0") + rect(xx - 20, y1, 40, 60, "#c9ccd0"))
    b.append(rect2(x0, y0, x1, y1, "url(#metal)", rx=10, stroke="#6b7177", sw=5))
    b.append(rect2(x0 + 150, y0 + 35, x0 + 300, y1 - 35, "#1d1d1d", rx=8))
    b.append(rect2(x0 + 165, y0 + 48, x0 + 230, y1 - 48, "#e8e8e8", rx=6))
    b.append(text((x0 + x1) / 2, y0 - 80, "SW700", 36, "#ffffff", "middle"))
    for k, lab in enumerate(("AEM", "BAT", "USB")):
        b.append(text(x0 + 120 + k * 135, y1 + 105, lab, 34, "#ffffff", "middle", "bold"))
    x0, y0, x1, y1 = box(t5, 395, 650, 460, 765)
    b.append(rect2(x0, y0, x1, y1, "#ece6d6", rx=8, stroke="#b6ad94", sw=4))
    b.append(rect2(x0 + 30, y0 + 40, x1 - 50, y1 - 40, "#d6cdb4", rx=4))
    for k in range(2):
        b.append(rect(x0 + 60, y0 + 70 + k * 120, 60, 60, "url(#gold)", rx=4))
    b.append(text(x1 + 20, y1 - 10, "P6", 36, "#ffffff", "start"))
    x0, y0, x1, y1 = box(t5, 470, 672, 512, 725)
    b.append(rect2(x0, y0, x1, y1, "#141414", rx=6, stroke="#555", sw=3))
    b.append(text(x1 + 15, y1, "ST1", 34, "#ffffff", "start"))

    # ---------- J102 / J101 (breakout 2x16, 2,54 mm) ----------
    for hdr, (yt, yb) in (("J102", J102_ROWS), ("J101", J101_ROWS)):
        x0 = J_COLS[0] - 55
        x1 = J_COLS[-1] + 55
        b.append(rect2(x0, yt - 55, x1, yb + 55, "none", rx=8, stroke="#e8e8e8", sw=6))
        for n in range(1, 33):
            x, y = j_pin_xy(hdr, n)
            pad, name, desc = BREAKOUT[(hdr, n)]
            cid = new(name, desc + " (pad de breakout de 2,54 mm, UG536)",
                      pos=(x, y, n == 1, False))
            b.append(hole_pin(cid, x, y, square=(n == 1), r=34))
            # serigrafia del pad: pares encima de la fila superior, impares debajo de la inferior
            col = PAD_COLORS.get(pad, "#7fd3e6")
            ty = (yt - 66) if n % 2 == 0 else (yb + 88)
            b.append(text(x, ty, pad, 28, col, "middle", "bold"))
        b.append(text(x0 - 25, yb + 14, "1", 32, "#ffffff", "end"))
        b.append(text(x0 - 25, yt + 14, "2", 32, "#ffffff", "end"))
        b.append(text(x1 + 25, yt + 14, "32", 32, "#ffffff", "start"))
        b.append(text(x1 + 25, yb + 14, "31", 32, "#ffffff", "start"))
        if hdr == "J102":
            b.append(text((x0 + x1) / 2, yb + 150, hdr, 46, "#ffffff", "middle", "bold"))
        else:
            b.append(text(x1 + 80, (yt + yb) / 2 + 14, hdr, 40, "#ffffff", "start", "bold"))

    # ---------- P200 / P201 (conectores de la radio board, 2x20, 1,27 mm) ----------
    for conn, (byt, byb) in (("P200", (140, 375)), ("P201", (1120, 1355))):
        x0, y0, x1, y1 = box(c14, 52, byt, 1220, byb)
        for k in range(20):
            xx = RB_COLS[k]
            b.append(rect(xx - 10, y0 - 22, 20, 30, "url(#gold)") + rect(xx - 10, y1 - 8, 20, 30, "url(#gold)"))
        b.append(rect2(x0, y0, x1, y1, "url(#plastic)", rx=10, stroke="#3a3a3a", sw=4))
        ix0, iy0, ix1, iy1 = box(c14, 103, byt + 47, 1168, byb - 47)
        b.append(rect2(ix0, iy0, ix1, iy1, "#050505", rx=6))
        for n in range(1, 41):
            x, y = rb_pin_xy(conn, n)
            cid = new(f"{conn}-{n}", f"{conn} pin {n} - conector de la radio board (2x20, 1,27 mm)",
                      sch_hybrid=True, pcb_hybrid=True)
            b.append(rect(x - 12, y - 12, 24, 24, "url(#gold)", rx=3, extra=f' id="{cid}pin"'))
        px, py = c14(87, byb - 20)
        b.append(circle(px + 15, py - 10, 14, "#ffffff"))
        b.append(text(x0 - 25, (y0 + y1) / 2 + 14, conn, 40, "#ffffff", "end", "bold"))

    # ---------- IC bajo la radio board (entre P200 y P201) ----------
    for (a, c_, d, e, lab) in ((115, 482, 258, 708, "U808"), (115, 790, 258, 1015, "U713"),
                               (638, 425, 722, 508, "U602"), (638, 548, 742, 672, "U800"),
                               (648, 713, 730, 797, "U805"), (648, 855, 730, 938, "U712"),
                               (693, 980, 775, 1060, "U714"), (762, 772, 832, 840, "Q800"),
                               (858, 730, 962, 855, "U806"), (937, 503, 1040, 628, "U802"),
                               (858, 928, 962, 1052, "U719"), (1035, 928, 1138, 1052, "U812"),
                               (1028, 808, 1082, 850, None), (472, 455, 512, 492, None),
                               (472, 515, 512, 552, None), (802, 450, 840, 508, None),
                               (802, 572, 840, 630, None), (442, 585, 485, 645, None)):
        x0, y0, x1, y1 = box(c14, a, c_, d, e)
        b.append(ic(x0, y0, x1, y1, lab, "qfn" if lab and lab.startswith("U") else "so", 30))
    for k, (a, c_) in enumerate(((330, 660), (330, 685), (330, 710), (330, 735), (330, 760),
                                 (330, 850), (330, 875), (330, 900), (330, 925), (330, 950),
                                 (600, 590), (600, 650), (760, 885), (1000, 470), (1060, 590),
                                 (1270, 735), (1150, 800), (900, 885), (440, 665), (500, 665))):
        x, y = c14(a, c_)
        b.append(passive(x, y, 40, 24, "c" if k % 2 else "r"))

    # ---------- lado derecho: D811-D814, P810, sensor U102, SW102, LEDs ----------
    for py in (345, 408, 505, 567):
        x, y = r14(240, py)
        b.append(rect(x - 30, y - 18, 60, 36, "#1c1c1c", rx=4) + rect(x - 30, y - 18, 14, 36, "#c9ccd0"))
    for (a, c_, d, e) in ((63, 325, 108, 383), (153, 348, 198, 395), (63, 485, 108, 543),
                          (153, 515, 198, 560), (57, 640, 100, 688), (133, 630, 203, 700)):
        x0, y0, x1, y1 = box(r14, a, c_, d, e)
        b.append(ic(x0, y0, x1, y1, None, "qfn"))
    x0, y0, x1, y1 = box(r14, 388, 232, 652, 648)
    b.append(rect2(x0, y0, x1, y1, "#ece6d6", rx=10, stroke="#b6ad94", sw=5))
    b.append(rect2(x0 + 20, y0 + 70, x0 + 90, y1 - 70, "#d6cdb4", rx=4))
    b.append(text((x0 + x1) / 2 + 30, (y0 + y1) / 2, "P810", 40, "#8a8270", "middle", rot=-90))
    x0, y0, x1, y1 = box(r14, 95, 1855, 320, 2250)
    for (yy0, yy1) in ((y0, y0 + (y1 - y0) * 0.42), (y0 + (y1 - y0) * 0.58, y1)):
        b.append(rect2(x0, yy0, x1, yy1, "#0b0c0e", rx=25, stroke="#4a4e54", sw=4))
    sx0, sy0, sx1, sy1 = box(r14, 145, 1948, 268, 2070)
    b.append(rect2(x0 + 40, sy0 - 20, x1 - 40, sy1 + 20, "url(#mb)", rx=6))
    b.append(ic(sx0, sy0, sx1, sy1, "U102", None, 26))
    x, y = r14(575, 1922)
    b.append(tact_switch(x, y, 175))
    b.append(text(x, y + 140, "SW102", 34, "#ffffff", "middle"))
    for (fn, a, c_, lab) in ((r14, 475, 2135, "LED908"), (b12, 1270, 312, "LED907"),
                             (b12, 120, 210, "LED909"), (b12, 800, 210, "LED900")):
        x, y = fn(a, c_)
        b.append(rect(x - 18, y - 28, 36, 56, "#f4f1e6", rx=5, stroke="#b9b29a", sw=3))

    # ---------- EXP header P100 (2x10 en angulo recto) ----------
    bx0, by0, bx1, by1 = box(r14, 615, 755, 720, 1800)
    for n in range(1, 21, 2):
        _, y = exp_xy(n)
        b.append(rect2(EXP_HOLE_X[0], y - 13, bx0 + 10, y + 13, "url(#metal)", rx=4))
        b.append(rect2(bx1 - 10, y - 13, MB_W + 200, y + 13, "url(#metal)", rx=4))
        b.append(rect2(MB_W + 185, y - 13, MB_W + 215, y + 13, "#c9ccd0", rx=6))
    b.append(rect2(bx0, by0, bx1, by1, "url(#plastic)", rx=12, stroke="#3a3a3a", sw=4))
    for n in range(1, 21, 2):
        _, y = exp_xy(n)
        b.append(line(bx0 + 5, y + 50, bx1 - 5, y + 50, "#3a3a3a", 4))
    for n in range(1, 21):
        x, y = exp_xy(n)
        full, short, edesc = EXP_NAMES[n]
        cid = new(f"EXP{n} {short}" if full.startswith("EXP") else f"EXP{n} {full}",
                  f"Expansion header (P100) pin {n}: {edesc} (UG536, tabla 3.1)",
                  pos=(x, y, n == 1, False))
        b.append(hole_pin(cid, x, y, square=(n == 1), r=30))
        if n % 2 == 0:
            b.append(text(x - 50, y + 12, f"{short} {n}", 32, "#ffffff", "end", "bold"))
        else:
            b.append(text(MB_W + 240, y + 12, f"{n} {short}", 32, "#ffffff", "start", "bold"))
    b.append(text((bx0 + bx1) / 2, by0 - 40, "EXP · P100", 40, "#ffffff", "middle", "bold"))

    # ---------- P801 Mini Simplicity, P701, P800 ----------
    x0, y0, x1, y1 = box(r14, 447, 2262, 707, 2402)
    b.append(rect2(x0, y0, x1, y1, "url(#plastic)", rx=8, stroke="#555", sw=4))
    for n in range(1, 11):
        x, y = dbg_xy(n)
        cid = new(f"P801-{n} {DBG_NAMES[n]}", f"P801 Mini Simplicity pin {n}: {DBG_NAMES[n]}",
                  pos=(x, y, n == 1, True))
        if n == 1:
            b.append(rect(x - 15, y - 15, 30, 30, "url(#gold)", rx=3, extra=f' id="{cid}pin"'))
        else:
            b.append(circle(x, y, 15, "url(#gold)", extra=f' id="{cid}pin"'))
    b.append(text(x0 - 15, y1 - 12, "1", 30, "#ffffff", "end"))
    b.append(text((x0 + x1) / 2, y0 - 25, "P801 DEBUG", 32, "#ffffff", "middle", "bold"))
    for (lab, a0, a1) in (("P701", 97, 542), ("P800", 712, 1145)):
        x0, y0, x1, y1 = box(b12, a0, 380, a1, 500)
        for k in range(10):
            xx = x0 + 28 + k * (x1 - x0 - 56) / 9
            b.append(rect(xx - 9, y0 - 40, 18, 40, "#c9ccd0") + rect(xx - 9, y1, 18, 40, "#c9ccd0"))
        b.append(rect2(x0, y0, x1, y1, "url(#plastic)", rx=8, stroke="#555", sw=4))
        b.append(rect2(x0 + 18, y0 + 18, x1 - 18, y1 - 18, "#050505", rx=4))
        for k in range(10):
            xx = x0 + 28 + k * (x1 - x0 - 56) / 9
            for yy in (y0 + 42, y1 - 42):
                b.append(rect(xx - 8, yy - 8, 16, 16, "url(#gold)", rx=2))
        b.append(text((x0 + x1) / 2, y0 - 55, lab, 34, "#ffffff", "middle"))
    for (a, c_, d, e) in ((145, 250, 235, 290), (320, 250, 408, 290), (452, 250, 540, 290),
                          (672, 225, 762, 265), (935, 250, 1025, 290), (1075, 250, 1165, 290)):
        x0, y0, x1, y1 = box(b12, a, c_, d, e)
        b.append(ic(x0, y0, x1, y1, None, "so"))
    for (a, c_, d, e) in ((1503, 300, 1550, 380), (1503, 410, 1550, 490)):
        x0, y0, x1, y1 = box(b12, a, c_, d, e)
        b.append(ic(x0, y0, x1, y1, None, "so"))

    # ---------- logotipo y serigrafia ----------
    lx, ly = b12(712, 140)
    ly -= 230
    b.append(f'<path d="M {f1(lx-190)} {f1(ly-10)} C {f1(lx-150)} {f1(ly-110)} {f1(lx+80)} {f1(ly-140)} '
             f'{f1(lx+190)} {f1(ly-95)} C {f1(lx+60)} {f1(ly-105)} {f1(lx-80)} {f1(ly-75)} {f1(lx-120)} {f1(ly+5)} Z" fill="#ffffff"/>')
    b.append(f'<path d="M {f1(lx+190)} {f1(ly+5)} C {f1(lx+150)} {f1(ly+105)} {f1(lx-80)} {f1(ly+130)} '
             f'{f1(lx-190)} {f1(ly+85)} C {f1(lx-60)} {f1(ly+95)} {f1(lx+80)} {f1(ly+65)} {f1(lx+120)} {f1(ly-15)} Z" fill="#ffffff"/>')
    tx, ty = b12(712, 140)
    b.append(text(tx, ty, "SILICON LABS", 92, "#ffffff", "middle", "bold", extra=' letter-spacing="18"'))
    mx, my = c14(615, 1440)
    b.append(text(mx, my + 10, "Wireless Pro Kit Mainboard", 52, "#ffffff", "middle", "bold"))
    b.append(text(mx, my + 80, "BRD4002A", 44, "#cfd3d8", "middle"))

    VX, VY, VW, VH = -170, -40, MB_W + 170 + 560, MB_H + 80
    bb = svg_doc(VX, VY, VW, VH, '<g id="breadboard">' + "".join(b) + "</g>", defs)
    icon = svg_doc(VX, VY, VW, VH, '<g id="icon">' + "".join(b) + "</g>", defs)

    # ---------- esquematico ----------
    bykey = {c["name"]: c for c in conns}
    pins = {}
    left = [("J101 · BREAKOUT INFERIOR", None)]
    for n in range(1, 33):
        nm = BREAKOUT[("J101", n)][1]
        pins[nm] = (bykey[nm]["id"], str(n))
        left.append((nm, nm.split(" ", 1)[1]))
    left += [(None, None), ("P801 · MINI SIMPLICITY", None)]
    for n in range(1, 11):
        nm = f"P801-{n} {DBG_NAMES[n]}"
        pins[nm] = (bykey[nm]["id"], str(n))
        left.append((nm, DBG_NAMES[n]))
    left += [(None, None), ("HOST", None), ("USB", "USB-C (J302)"), ("ETHERNET", "ETHERNET (P1)")]
    pins["USB"] = (usb, "")
    pins["ETHERNET"] = (eth, "")
    right = [("J102 · BREAKOUT SUPERIOR", None)]
    for n in range(1, 33):
        nm = BREAKOUT[("J102", n)][1]
        pins[nm] = (bykey[nm]["id"], str(n))
        right.append((nm, nm.split(" ", 1)[1]))
    right += [(None, None), ("P100 · EXP HEADER", None)]
    for n in range(1, 21):
        full, short, edesc = EXP_NAMES[n]
        nm = f"EXP{n} {short}" if full.startswith("EXP") else f"EXP{n} {full}"
        pins[nm] = (bykey[nm]["id"], str(n))
        right.append((nm, f"{full} {short}" if full.startswith("EXP") else full))
    s, bt, bbot = sch_layout(left, right, pins, "BRD4002A Wireless Pro Kit Mainboard",
                             "Kit FG25-PK6011A · radio board en P200/P201", 300, 2100)
    # P200/P201: ocultos en el esquematico (solo se conectan en protoboard)
    for c in conns:
        if c.get("sch_hybrid"):
            s.append(hidden(c["id"], 1200, bt + 30))
    sch = svg_doc(0, 0, 2400, bbot + 150, '<g id="schematic">' + "".join(s) + "</g>")

    # ---------- PCB ----------
    ps = [rect(0, 0, MB_W, MB_H, "none", rx=47, stroke="#ffffff", sw=8)]
    for (fn, a, c_, d, e, lab) in ((t5, 580, 195, 968, 637, "LCD"), (c14, 52, 140, 1220, 375, "P200"),
                                   (c14, 52, 1120, 1220, 1355, "P201"), (r14, 615, 755, 720, 1800, ""),
                                   (b12, 97, 380, 542, 500, "P701"), (b12, 712, 380, 1145, 500, "P800")):
        x0, y0, x1, y1 = box(fn, a, c_, d, e)
        ps.append(rect2(x0, y0, x1, y1, "none", rx=6, stroke="#ffffff", sw=6))
        if lab:
            ps.append(text((x0 + x1) / 2, (y0 + y1) / 2 + 15, lab, 44, "#ffffff", "middle"))
    ps.append(rect(RB_X0, RB_Y0 + 520, RB_W, RB_H - 520, "none", stroke="#ffffff", sw=4,
                   extra=' stroke-dasharray="40 30"'))
    ps.append(text(J_COLS[0] - 80, J102_ROWS[1] + 15, "J102", 36, "#ffffff", "end"))
    ps.append(text(J_COLS[0] - 80, J101_ROWS[1] + 15, "J101", 36, "#ffffff", "end"))
    ps.append(text(4570, 600, "EXP", 40, "#ffffff", "middle"))
    cu = []
    for c in conns:
        if c.get("pos"):
            x, y, sq, small = c["pos"]
            cu.append(pcb_tht(c["id"], x, y, square=sq, r_out=20 if small else 40, r_hole=10 if small else 20))
        else:
            cu.append(hidden(c["id"], 10, 10))
    pcb = svg_doc(0, 0, MB_W, MB_H, '<g id="silkscreen">' + "".join(ps) + "</g>"
                  '<g id="copper1"><g id="copper0">' + "".join(cu) + "</g></g>")

    f = fzp(mid, "BRD4002A Wireless Pro Kit Mainboard (FG25-PK6011A)", "MB",
            "Silicon Labs Pro Kit",
            {"board": "BRD4002A rev A04", "kit": "FG25-PK6011A (con radio board BRD4270B)",
             "debugger": "SEGGER J-Link + VCOM + AEM", "connectors": "J101/J102 2x16, EXP 2x10, P801, USB-C, Ethernet",
             "role": "Programador de taller / RCP del PC"},
            "Placa base Wireless Pro Kit de Silicon Labs, dibujada a escala 1:1 desde el plano de montaje "
            "PCB4002A A04 (125 x 60 mm). La radio board BRD4270B se coloca encima: sus pines de P200/P201 "
            "caen exactamente sobre los de esta placa y Fritzing los conecta solos en la vista de protoboard. "
            "Conectores: J101 (abajo) y J102 (arriba) 2x16 de 2,54 mm, EXP header P100 de 20 pines, "
            "Mini Simplicity P801, USB-C J302 y Ethernet P1. Programar el nodo: VDD->VRF, GND, DIO->F0, "
            "CLK->F1, NRST->F4; VCOM: PA08->F6, PA09->F7, PA00->F8, PA10->F9 y puente VMCU->F5 "
            "(pads de breakout F*). Nombres de J101/J102, EXP y P801 segun UG536 (BRD4270B).",
            ["Silicon Labs", "BRD4002A", "Wireless Pro Kit", "FG25-PK6011A", "EFR32FG25", "Wi-SUN", "WiLink"],
            files, conns, mb_buses(conns))
    return build_fzpz("BRD4002A_ProKit_mainboard.fzpz", mid, f, {
        "breadboard": (files["bb"], bb), "schematic": (files["sch"], sch),
        "pcb": (files["pcb"], pcb), "icon": (files["icon"], icon)})


# ==========================================================================
# 2) BRD4270B EFR32FG25 902-928 MHz +16 dBm Radio Board
# ==========================================================================
def radioboard():
    mid = "WiLink_SiLabs_BRD4270B_FG25_RadioBoard_v2"
    files = files_for("wilink_brd4270b")
    defs = (COMMON_DEFS
            + lin_grad("rb", "#22344f", "#111c2c")
            + lin_grad("icbody", "#2a2a2a", "#141414")
            + lin_grad("chip", "#2b2b2b", "#121212"))
    W, H = RB_W, RB_H
    b = []
    conns = []

    def L(x, y):  # coordenadas de la placa base -> locales de la radio board
        return x - RB_X0, y - RB_Y0

    # placa
    b.append(rect(14, 20, W, H, "#000000", rx=36, extra=' opacity="0.45"'))
    b.append(rect(0, 0, W, H, "url(#rb)", rx=36, stroke="#3a5680", sw=8))
    b.append(rect(14, 14, W - 28, H - 28, "none", rx=30, stroke="#c9a24a", sw=6, extra=' opacity="0.55"'))

    # ---- zona RF + SMA (arriba) ----
    cxs = W / 2
    b.append(rect(cxs - 140, -30, 280, 150, "url(#gold)", rx=8, stroke="#8a6a20", sw=4))
    b.append(rect(cxs - 120, -150, 240, 125, "url(#metal)", rx=6, stroke="#6b7177", sw=4))
    b.append(hexagon(cxs, -190, 125, "url(#gold)", "#8a6a20", 6))
    b.append(rect(cxs - 100, -470, 200, 300, "url(#gold)", rx=8, stroke="#8a6a20", sw=4))
    for k in range(7):
        yy = -455 + k * 40
        b.append(line(cxs - 100, yy, cxs + 100, yy + 18, "#8a6a20", 6))
    b.append(circle(cxs, -470, 62, "#d9b25a", "#8a6a20", 5))
    b.append(circle(cxs, -470, 18, "#f6e3a8"))
    b.append(text(cxs + 150, -300, "SMA", 46, "#ffffff", "start", "bold"))
    b.append(text(cxs + 150, -245, "902-928 MHz", 34, "#cfd3d8", "start"))
    # tierra coplanar y red de adaptacion
    b.append(rect(cxs - 230, 120, 460, 520, "#b08a3a", rx=10, extra=' opacity="0.28"'))
    b.append(rect(cxs - 22, 110, 44, 470, "url(#gold)"))
    for k, yy in enumerate((170, 260, 350, 440, 520)):
        b.append(passive(cxs - 32, yy, 64, 38, "l" if k % 2 == 0 else "c"))
        b.append(passive(cxs + 55, yy + 2, 60, 34, "c"))
    for k in range(12):
        b.append(circle(cxs - 200, 150 + k * 40, 9, "#0d1622") + circle(cxs + 200, 150 + k * 40, 9, "#0d1622"))
    b.append(text(cxs - 250, 600, "RF", 40, "#ffffff", "end", "bold"))

    # ---- EFR32FG25 (QFN56, 8 x 8 mm), entre las dos filas de conectores ----
    cx, cy, s = W / 2, 1225, 315
    DY = 355
    b.append(rect(cx - s / 2 - 30, cy - s / 2 - 30, s + 60, s + 60, "#0d1622", rx=6))
    for k in range(14):
        o = -s / 2 + 18 + k * (s - 36) / 13
        b.append(rect(cx + o - 6, cy - s / 2 - 22, 12, 26, "#c9ccd0") + rect(cx + o - 6, cy + s / 2 - 4, 12, 26, "#c9ccd0"))
        b.append(rect(cx - s / 2 - 22, cy + o - 6, 26, 12, "#c9ccd0") + rect(cx + s / 2 - 4, cy + o - 6, 26, 12, "#c9ccd0"))
    b.append(rect(cx - s / 2, cy - s / 2, s, s, "url(#chip)", rx=10, stroke="#000", sw=4))
    b.append(circle(cx - s / 2 + 40, cy - s / 2 + 40, 14, "#3a3a3a"))
    b.append(text(cx, cy - 30, "EFR32FG25", 50, "#d8d8d8", "middle", "bold"))
    b.append(text(cx, cy + 25, "B222F1920", 34, "#a8a8a8", "middle"))
    b.append(text(cx, cy + 70, "IM56", 34, "#a8a8a8", "middle"))
    b.append(rect(cxs - 22, 580, 44, cy - s / 2 - 600, "url(#gold)"))
    # cristales, flash, DC-DC y pasivos
    b.append(rect(150, 760 + DY, 210, 150, "url(#metal)", rx=14, stroke="#7d848b", sw=4))
    b.append(text(255, 850 + DY, "39 MHz", 34, "#333333", "middle", "bold"))
    b.append(rect(170, 960 + DY, 170, 80, "url(#metal)", rx=10, stroke="#7d848b", sw=4))
    b.append(text(255, 1012 + DY, "32k", 30, "#333333", "middle"))
    b.append(ic(880, 760 + DY, 1080, 900 + DY, "FLASH", "so", 30))
    b.append(rect(900, 960 + DY, 170, 150, "#2f2f2f", rx=20, stroke="#000", sw=4))
    b.append(circle(985, 1035 + DY, 50, "#3d3d3d"))
    b.append(text(985, 1150 + DY, "DC-DC", 28, "#cfd3d8", "middle"))
    for k, (x, y) in enumerate(((430, 680), (480, 680), (790, 680), (740, 680), (430, 1090), (480, 1090),
                                (560, 1110), (680, 1110), (790, 1090), (740, 1090), (380, 820),
                                (380, 900), (820, 820), (820, 900), (600, 1180), (660, 1180))):
        b.append(passive(x, y + DY, 34 if k % 2 else 48, 48 if k % 2 else 34, "c" if k % 3 else "r"))

    # ---- serigrafia ----
    b.append(text(50, 250, "BRD4270B", 64, "#ffffff", "start", "bold"))
    b.append(text(50, 315, "EFR32FG25", 36, "#cfd8e6", "start"))
    b.append(text(50, 365, "902-928 MHz", 36, "#cfd8e6", "start"))
    b.append(text(50, 415, "+16 dBm", 36, "#cfd8e6", "start"))
    b.append(rect(890, 200, 300, 140, "#f2f2f0", rx=8))
    b.append(text(1040, 250, "FG25-RB4270B", 30, "#222222", "middle", "bold"))
    for k in range(10):
        b.append(rect(915 + k * 26, 275, 14 if k % 2 else 8, 45, "#222222"))
    b.append(text(W / 2, 1850, "SILICON LABS", 46, "#ffffff", "middle", "bold", extra=' letter-spacing="8"'))

    # ---- conectores inferiores (machos, debajo de la placa) ----
    for conn in ("P200", "P201"):
        ys = [rb_pin_xy(conn, n)[1] for n in (1, 2)]
        x0, _ = L(RB_COLS[0] - 45, 0)
        x1, _ = L(RB_COLS[-1] + 45, 0)
        _, y0 = L(0, min(ys) - 45)
        _, y1 = L(0, max(ys) + 45)
        b.append(rect2(x0, y0, x1, y1, "none", rx=8, stroke="#e8e8e8", sw=4, extra=' stroke-dasharray="20 14"'))
        for n in range(1, 41):
            x, y = L(*rb_pin_xy(conn, n))
            cid = f"connector{len(conns)}"
            conns.append({"id": cid, "name": f"{conn}-{n}", "type": "male",
                          "desc": f"{conn} pin {n} - conector inferior de la radio board; encaja en {conn} del BRD4002A",
                          "sch_hybrid": True, "pcb_hybrid": True})
            b.append(rect(x - 11, y - 11, 22, 22, "url(#gold)", rx=3, extra=f' id="{cid}pin" opacity="0.9"'))
        b.append(text(x1 - 10, y0 - 15, f"{conn} (debajo)", 32, "#e8e8e8", "end"))
        b.append(circle(x0 + 20, y1 - 18, 10, "#ffffff"))

    bb = svg_doc(-20, -560, W + 60, H + 600, '<g id="breadboard">' + "".join(b) + "</g>", defs)
    icon = svg_doc(-20, -560, W + 60, H + 600, '<g id="icon">' + "".join(b) + "</g>", defs)

    # ---- esquematico (solo simbolo; P200/P201 se conectan en protoboard) ----
    s = [rect(300, 300, 1600, 900, "#FFFFFF", stroke=SCH_LINE, sw=12),
         text(1100, 240, "BRD4270B Radio Board", 70, "#000", "middle", "bold"),
         text(1100, 560, "EFR32FG25B222F1920IM56", 60, "#000", "middle"),
         text(1100, 660, "902-928 MHz · +16 dBm · SMA", 52, "#333", "middle"),
         text(1100, 820, "Se monta sobre P200/P201 del BRD4002A", 44, "#8a1c1c", "middle"),
         text(1100, 890, "(conexion en la vista de protoboard)", 44, "#8a1c1c", "middle"),
         line(1100, 300, 1100, 120, SCH_LINE, 10),
         f'<polyline points="1000,20 1100,120 1200,20" fill="none" stroke="#000" stroke-width="10"/>',
         line(1100, 20, 1100, 120, SCH_LINE, 10),
         text(1140, 60, "ANT", 44, "#000", "start")]
    for c in conns:
        s.append(hidden(c["id"], 1100, 1000))
    sch = svg_doc(0, 0, 2200, 1300, '<g id="schematic">' + "".join(s) + "</g>")

    ps = [rect(0, 0, W, H, "none", rx=36, stroke="#ffffff", sw=8),
          text(W / 2, H / 2, "BRD4270B", 70, "#ffffff", "middle"),
          rect(W / 2 - 140, -30, 280, 150, "none", stroke="#ffffff", sw=6)]
    cu = [hidden(c["id"], W / 2, H / 2) for c in conns]
    pcb = svg_doc(-20, -60, W + 40, H + 80, '<g id="silkscreen">' + "".join(ps) + "</g>"
                  '<g id="copper1"><g id="copper0">' + "".join(cu) + "</g></g>")

    f = fzp(mid, "BRD4270B EFR32FG25 Radio Board (FG25-RB4270B)", "RB", "Silicon Labs Pro Kit",
            {"chip": "EFR32FG25B222F1920IM56", "band": "902-928 MHz", "tx power": "+16 dBm",
             "antenna": "SMA", "mates with": "BRD4002A P200/P201"},
            "Radio board de Silicon Labs con el EFR32FG25 (Wi-SUN FAN, 902-928 MHz, +16 dBm, SMA). "
            "Para usarla en Fritzing: en la vista de protoboard, arrastrala encima del BRD4002A hasta que "
            "sus pines P200/P201 (cuadros dorados) coincidan con los de la placa base; Fritzing los conecta "
            "y todas las senales del radio quedan disponibles en J101/J102, EXP y P801.",
            ["Silicon Labs", "BRD4270B", "FG25-RB4270B", "EFR32FG25", "radio board", "Wi-SUN", "WiLink"],
            files, conns)
    return build_fzpz("BRD4270B_FG25_radio_board.fzpz", mid, f, {
        "breadboard": (files["bb"], bb), "schematic": (files["sch"], sch),
        "pcb": (files["pcb"], pcb), "icon": (files["icon"], icon)})


# ==========================================================================
# 3) NODO: Silent Smart WS8858 Wi-SUN DB
# ==========================================================================
def nodo():
    mid = "WiLink_SilentSmart_WS8858_WiSUN_DB_v2"
    files = files_for("wilink_ws8858_wisun_db")

    top = ["GND", "3V6", "PD06", "PD07", "PA11", "PA10", "PA09", "PA08",
           "NRST", "PA07", "PA06", "PA03", "PA00", "PB04"]
    bot = ["GND", "PC00", "GND", "IOVDD", "PC01", "PC02", "PC03", "PC04",
           "PC05", "PC06", "PC09", "PC10", "PC07", "PC08"]
    # Header trasero J3 (2x10). Serigrafia de la cara de atras, vista desde el frente:
    # columna externa (junto al borde) y columna interna, de arriba hacia abajo.
    j3_outer = ["GND", "PB0/T0", "PA5/CT", "PB2/T1", None, "PB4/K1", "NRST", "SWCLK", "GND", None]
    j3_inner = ["3V6", "PB1/R0", "PA4/RT", "PB3/R1", "PD5/ACK", "PD3/K2", "PD2/AUX", "SWDIO", "IOVDD", None]
    notes = {
        "PA08": "PA08 - EUSART TX de la consola SoC Socket (radio -> Pi)",
        "PA09": "PA09 - EUSART RX de la consola SoC Socket (Pi -> radio)",
        "PA10": "PA10 - CTS (solo con VCOM del BRD4002A)",
        "PA00": "PA00 - RTS (solo con VCOM del BRD4002A)",
        "3V6": "Alimentacion del modulo. Usar 3,3 V. NUNCA 5 V",
        "IOVDD": "Alimentacion de E/S. Usar 3,3 V",
        "GND": "Tierra",
        "NRST": "Reset del EFR32FG25 (activo en bajo)",
        "PB0/T0": "PB00 - TX0 (UART)", "PB1/R0": "PB01 - RX0 (UART)",
        "PB2/T1": "PB02 - TX1 (UART)", "PB3/R1": "PB03 - RX1 (UART)",
        "PA4/RT": "PA04 - RTS", "PA5/CT": "PA05 - CTS",
        "PB4/K1": "PB04 - tecla K1", "PD3/K2": "PD03 - tecla K2",
        "PD5/ACK": "PD05 - ACK", "PD2/AUX": "PD02 - AUX",
        "SWDIO": "Debug SWDIO", "SWCLK": "Debug SWCLK",
    }
    X0, PITCH, YT, YB = 180, 100, 100, 1940
    conns = []  # (cid, name, x, y, square, header, pinnum)
    for k in range(14):
        idx = 13 - k
        conns.append((f"connector{k}", top[idx], X0 + PITCH * idx, YT, k == 0, "J1", k + 1))
    for k in range(14):
        idx = 13 - k
        conns.append((f"connector{14+k}", bot[idx], X0 + PITCH * idx, YB, k == 0, "J2", k + 1))
    J3X = {"outer": 150, "inner": 250}
    j3_ids = {}
    nxt = 28
    for r in range(10):
        for col, lst, pn in (("outer", j3_outer, 2 * r + 1), ("inner", j3_inner, 2 * r + 2)):
            if lst[r] is None:
                continue
            cid = f"connector{nxt}"
            nxt += 1
            conns.append((cid, lst[r], J3X[col], 530 + 100 * r, pn == 1, "J3", pn))
            j3_ids[pn] = cid

    # ---------------- breadboard ----------------
    defs = (COMMON_DEFS
            + lin_grad("nboard", "#24272c", "#121417")
            + lin_grad("nmod", "#2f6cc9", "#1a4592")
            + lin_grad("nshield", "#ffffff", "#e3e7ec"))
    b = []
    BW, BH = 1860, 2050
    b.append(rect(0, 0, BW, BH, "url(#nboard)", rx=40, stroke="#3a3e44", sw=8))
    b.append(rect(120, 165, 1420, 240, "#f2f2f0", rx=8))
    b.append(rect(120, 1600, 1420, 270, "#f2f2f0", rx=8))
    b.append(rect(110, 25, 1440, 150, "none", rx=10, stroke="#d9d9d9", sw=8))
    b.append(rect(110, 1865, 1440, 150, "none", rx=10, stroke="#d9d9d9", sw=8))
    for i in range(1, 14):
        x = X0 + PITCH * i - 50
        b.append(line(x, 175, x, 395, "#1a1a1a", 5))
        b.append(line(x, 1610, x, 1860, "#1a1a1a", 5))
    for i, name in enumerate(top):
        b.append(text(X0 + PITCH * i - 22, 285, name, 60, "#111111", "middle", "bold", rot=90))
    for i, name in enumerate(bot):
        b.append(text(X0 + PITCH * i - 22, 1735, name, 60, "#111111", "middle", "bold", rot=90))
    for cid, name, x, y, sq, hdr, n in conns:
        if hdr in ("J1", "J2"):
            b.append(hole_pin(cid, x, y, sq))
    # ---- header trasero J3 ----
    b.append(rect(95, 475, 210, 1010, "none", rx=12, stroke="#5a5e64", sw=6))
    b.append(text(200, 458, "J3 · serigrafia trasera", 30, "#aab0b7", "middle"))
    for r in range(10):
        y = 530 + 100 * r
        for col, lst in (("outer", j3_outer), ("inner", j3_inner)):
            if lst[r] is None:
                b.append(hole_pin(None, J3X[col], y, r=34))
        if j3_outer[r]:
            b.append(rect(-175, y - 27, 150, 54, "#f2f2f0", rx=8))
            b.append(line(-25, y, 115, y, "#f2f2f0", 5))
            b.append(text(-100, y + 11, j3_outer[r], 30, "#111111", "middle", "bold"))
        if j3_inner[r]:
            b.append(rect(290, y - 27, 136, 54, "#f2f2f0", rx=8))
            b.append(text(358, y + 11, j3_inner[r], 28, "#111111", "middle", "bold"))
    for cid, name, x, y, sq, hdr, n in conns:
        if hdr == "J3":
            b.append(hole_pin(cid, x, y, sq, r=34))
    # pads SMD bajo el modulo
    for j in range(3):
        for i in range(2):
            b.append(rect(540 + j * 45, 1330 + i * 50, 30, 34, "url(#gold)", rx=3))
    b.append(rect(700, 1335, 55, 30, "#2a2a2a", rx=3) + rect(700, 1335, 10, 30, "#c9ccd0") + rect(745, 1335, 10, 30, "#c9ccd0"))

    # ---- modulo WS8858FLS ----
    MX, MY, MW, MH = 443, 680, 905, 603
    b.append(rect(MX + 8, MY + 10, MW, MH, "#000000", rx=14, extra=' opacity="0.35"'))
    b.append(rect(MX, MY, MW, MH, "url(#nmod)", rx=14, stroke="#163a7a", sw=6))
    for i in range(20):
        x = MX + 30 + i * (MW - 60) / 19
        b.append(rect(x - 11, MY - 14, 22, 44, "url(#gold)", rx=4))
        b.append(rect(x - 11, MY + MH - 30, 22, 44, "url(#gold)", rx=4))
    for i in range(13):
        y = MY + 35 + i * (MH - 70) / 12
        b.append(rect(MX - 14, y - 11, 44, 22, "url(#gold)", rx=4))
    for i in range(4):
        y = MY + 40 + i * 50
        b.append(rect(MX + MW - 30, y - 11, 44, 22, "url(#gold)", rx=4))
    comp = [(1080, 735, 60, 32), (1160, 735, 60, 32), (1240, 735, 32, 60),
            (1080, 800, 32, 55), (1130, 810, 60, 32), (1210, 820, 60, 32),
            (1090, 880, 60, 32), (1180, 880, 32, 60), (1250, 900, 60, 32),
            (1090, 950, 32, 55), (1140, 960, 60, 32), (1230, 980, 60, 32),
            (1080, 1040, 60, 32), (1170, 1040, 32, 60), (1250, 1060, 60, 32)]
    for k, (x, y, w, h) in enumerate(comp):
        b.append(passive(x, y, w, h, "c" if k % 3 else "r"))
    b.append(rect(480, 720, 110, 70, "url(#metal)", rx=6) + rect(610, 720, 70, 70, "#2b2b2b", rx=4))
    b.append(rect(480, 1180, 120, 60, "#c9a074", rx=4) + rect(620, 1185, 60, 50, "#2b2b2b", rx=3))
    b.append(rect(624, 838, 417, 339, "url(#nshield)", rx=26, stroke="#c9ced4", sw=6))
    b.append('<polyline points="740,915 775,1005 812,935 849,1005 884,915" fill="none" '
             'stroke="#3d7fd6" stroke-width="22" stroke-linejoin="round" stroke-linecap="round"/>')
    b.append('<polyline points="812,935 832,985" fill="none" stroke="#6fb0f0" stroke-width="10"/>')
    for r, op in ((40, 1), (70, 0.75), (100, 0.5)):
        b.append(f'<path d="M {812 - r*0.7:.1f} {900 - r*0.3:.1f} A {r} {r} 0 0 1 {812 + r*0.7:.1f} {900 - r*0.3:.1f}" '
                 f'fill="none" stroke="#3d7fd6" stroke-width="12" stroke-linecap="round" opacity="{op}"/>')
    b.append(text(832, 1065, "SILENT SMART", 40, "#3a5f95", "middle", "bold"))
    b.append(text(832, 1120, "WS8858FLS  EFR32FG25", 30, "#6b7280", "middle"))
    b.append(circle(1236, 1205, 44, "url(#metal)", "#7d848b", 4))
    b.append(circle(1236, 1205, 24, "#d9b25a") + circle(1236, 1205, 9, "#6e5420"))
    # pista de RF + antena helicoidal
    b.append(rect(1348, 940, 330, 40, "url(#gold)"))
    b.append(rect(1610, 870, 150, 55, "url(#gold)", rx=4) + rect(1610, 995, 150, 55, "url(#gold)", rx=4))
    for x in (1420, 1520):
        b.append(passive(x, 935, 55, 50, "c"))
    for i in range(11):
        cx = 1690 + 36 * i
        b.append(f'<ellipse cx="{cx}" cy="960" rx="16" ry="82" fill="none" stroke="#8a4512" stroke-width="24"/>')
        b.append(f'<ellipse cx="{cx}" cy="960" rx="16" ry="82" fill="none" stroke="url(#copper)" stroke-width="16"/>')
    b.append(text(1860, 1100, "ANT 915 MHz", 34, "#cfd3d8", "middle"))
    # serigrafia
    b.append(text(1100, 470, "EFR32FG25", 62, "#ffffff", "start", "bold"))
    b.append(text(1100, 545, "WS8858", 62, "#ffffff", "start", "bold"))
    b.append(text(1100, 620, "Wi SUN-DB", 62, "#ffffff", "start", "bold"))
    b.append('<polyline points="1615,470 1650,560 1690,490 1730,560 1765,470" fill="none" '
             'stroke="#ffffff" stroke-width="18" stroke-linejoin="round" stroke-linecap="round"/>')
    b.append('<path d="M 1640 450 A 60 60 0 0 1 1740 450" fill="none" stroke="#ffffff" stroke-width="10"/>')
    b.append(text(1800, 705, "SILENT SMART", 40, "#ffffff", "middle", "bold", rot=-90))
    b.append('<path d="M 930 1440 C 960 1380 1100 1370 1150 1400 C 1080 1395 1000 1410 970 1450 Z" fill="#ffffff"/>')
    b.append('<path d="M 1150 1440 C 1120 1500 980 1510 930 1480 C 1000 1485 1080 1470 1110 1430 Z" fill="#ffffff"/>')
    b.append(text(1040, 1560, "SILICON LABS", 62, "#ffffff", "middle", "bold"))
    b.append('<polygon points="1420,1575 1745,1575 1745,1250" fill="#ffffff"/>')
    b.append('<path d="M 1610 1520 L 1650 1430 L 1690 1440 L 1700 1400" fill="none" stroke="#111111" stroke-width="16" stroke-linecap="round" stroke-linejoin="round"/>')
    b.append(line(1560, 1440, 1700, 1560, "#111111", 10))
    for (hx, hy) in ((1730, 140), (1730, 1915)):
        b.append(hexagon(hx, hy, 105, "#111214", "#3b3f45"))
        b.append(circle(hx, hy, 45, "#dfe3e8", "#9aa1a8", 6))
    b.append(text(60, 110, "J1", 44, "#cfd3d8", "middle", "bold"))
    b.append(text(60, 1955, "J2", 44, "#cfd3d8", "middle", "bold"))
    b.append(text(1580, 110, "1", 40, "#cfd3d8", "middle", "bold"))
    b.append(text(1580, 1955, "1", 40, "#cfd3d8", "middle", "bold"))

    VX, VW = -190, 2120 + 190
    bb = svg_doc(VX, 0, VW, BH, '<g id="breadboard">' + "".join(b) + "</g>", defs)
    icon = svg_doc(VX, 0, VW, BH, '<g id="icon">' + "".join(b) + "</g>", defs)

    # ---------------- esquematico ----------------
    pins = {}
    for cid, name, x, y, sq, hdr, n in conns:
        pins[f"{hdr}:{name}:{n}"] = (cid, f"{hdr}-{n}")

    def k(hdr, name, n=None):
        cands = [key for key in pins if key.startswith(f"{hdr}:{name}:")]
        if n is not None:
            cands = [key for key in cands if key.endswith(f":{n}")]
        return cands[0]

    alias = {"PA08": "PA08 / TX", "PA09": "PA09 / RX", "PA10": "PA10 / CTS", "PA00": "PA00 / RTS",
             "3V6": "3V6 (3,3 V)"}
    left = [("ALIMENTACION · J1/J2", None), (k("J1", "3V6"), alias["3V6"]), (k("J2", "IOVDD"), "IOVDD"),
            (k("J1", "GND"), "GND"), (k("J2", "GND", 12), "GND"), (k("J2", "GND", 14), "GND"),
            (k("J1", "NRST"), "NRST"), (None, None), ("PUERTO A · J1", None)]
    for p in ("PA00", "PA03", "PA06", "PA07", "PA08", "PA09", "PA10", "PA11"):
        left.append((k("J1", p), alias.get(p, p)))
    left += [(None, None), ("J3 · HEADER TRASERO", None),
             (k("J3", "3V6"), "3V6"), (k("J3", "IOVDD"), "IOVDD"), (k("J3", "GND", 1), "GND"),
             (k("J3", "GND", 17), "GND"), (k("J3", "NRST"), "NRST"), (k("J3", "SWDIO"), "SWDIO"),
             (k("J3", "SWCLK"), "SWCLK"), (k("J3", "PD2/AUX"), "PD02 / AUX"),
             (k("J3", "PD3/K2"), "PD03 / K2"), (k("J3", "PD5/ACK"), "PD05 / ACK")]
    right = [("PUERTO B / D · J1", None), (k("J1", "PB04"), "PB04"), (k("J1", "PD06"), "PD06"),
             (k("J1", "PD07"), "PD07"), (None, None), ("PUERTO C · J2", None)]
    for p in ("PC00", "PC01", "PC02", "PC03", "PC04", "PC05", "PC06", "PC07", "PC08", "PC09", "PC10"):
        right.append((k("J2", p), p))
    right += [(None, None), ("J3 · HEADER TRASERO", None),
              (k("J3", "PA4/RT"), "PA04 / RTS"), (k("J3", "PA5/CT"), "PA05 / CTS"),
              (k("J3", "PB0/T0"), "PB00 / TX0"), (k("J3", "PB1/R0"), "PB01 / RX0"),
              (k("J3", "PB2/T1"), "PB02 / TX1"), (k("J3", "PB3/R1"), "PB03 / RX1"),
              (k("J3", "PB4/K1"), "PB04 / K1")]
    s, bt, bbot = sch_layout(left, right, pins, "WS8858 Wi-SUN DB", "EFR32FG25 · Silent Smart", 300, 1700)
    s.append(text(1000, bt + 90, "915 MHz", 50, "#555555", "middle"))
    sch = svg_doc(0, 0, 2000, bbot + 150, '<g id="schematic">' + "".join(s) + "</g>")

    # ---------------- PCB ----------------
    ps = [rect(0, 0, BW, BH, "none", rx=40, stroke="#ffffff", sw=8),
          rect(MX, MY, MW, MH, "none", rx=14, stroke="#ffffff", sw=6),
          text(1100, 520, "WS8858 Wi-SUN DB", 50, "#ffffff", "start"),
          text(X0 - 90, YT + 15, "J1", 40, "#ffffff", "end"),
          text(X0 - 90, YB + 15, "J2", 40, "#ffffff", "end"),
          text(200, 450, "J3", 40, "#ffffff", "middle")]
    for i, name in enumerate(top):
        ps.append(text(X0 + PITCH * i, 230, name, 30, "#ffffff", "middle", rot=90))
    for i, name in enumerate(bot):
        ps.append(text(X0 + PITCH * i, 1760, name, 30, "#ffffff", "middle", rot=90))
    for (hx, hy) in ((1730, 140), (1730, 1915)):
        ps.append(circle(hx, hy, 70, "none", "#ffffff", 6))
    cu = [pcb_tht(cid, x, y, sq) for cid, name, x, y, sq, hdr, n in conns]
    for r in range(10):
        for col, lst in (("outer", j3_outer), ("inner", j3_inner)):
            if lst[r] is None:
                cu.append(pcb_tht(None, J3X[col], 530 + 100 * r))
    pcb = svg_doc(0, 0, BW, BH, '<g id="silkscreen">' + "".join(ps) + "</g>"
                  '<g id="copper1"><g id="copper0">' + "".join(cu) + "</g></g>")

    connectors = [{"id": cid, "name": name, "desc": f"{hdr} pin {n}: " + notes.get(name, name)
                   + (" (serigrafia de la cara trasera)" if hdr == "J3" else "")}
                  for cid, name, x, y, sq, hdr, n in conns]
    # Pines con la misma senal en J1/J2/J3: Fritzing los trata como un solo nodo
    by = {}
    for cid, name, x, y, sq, hdr, n in conns:
        by.setdefault(name, []).append(cid)
    buses = {"GND": by["GND"], "3V6": by["3V6"], "IOVDD": by["IOVDD"], "NRST": by["NRST"],
             "PB04": by["PB04"] + by["PB4/K1"]}
    f = fzp(mid, "WS8858 Wi-SUN DB (EFR32FG25)", "NODO", "Wi-SUN radio module",
            {"chip": "EFR32FG25", "module": "WS8858FLS (Silent Smart / Micromu)",
             "band": "902-928 MHz", "role": "Nodo Wi-SUN (SoC Socket)", "voltage": "3,3 V (nunca 5 V)"},
            "Placa de desarrollo Silent Smart con el modulo WS8858FLS (EFR32FG25, Wi-SUN FAN, 902-928 MHz). "
            "J1 = fila superior (pin 1 = PB04), J2 = fila inferior (pin 1 = PC08), J3 = header 2x10 "
            "lateral con los nombres de la serigrafia trasera (UART0 PB00/PB01, UART1 PB02/PB03, "
            "RTS/CTS PA04/PA05, SWD, teclas K1/K2). Los pines GND, 3V6, IOVDD, NRST y PB04 repetidos "
            "estan unidos internamente. En WiLink: PA08 = TX y PA09 = RX de la consola SoC Socket a 115200.",
            ["Wi-SUN", "EFR32FG25", "WS8858", "Silent Smart", "915 MHz", "WiLink"],
            files, connectors, buses)
    return build_fzpz("WS8858_WiSUN_DB_nodo.fzpz", mid, f, {
        "breadboard": (files["bb"], bb), "schematic": (files["sch"], sch),
        "pcb": (files["pcb"], pcb), "icon": (files["icon"], icon)})


# ==========================================================================
def validar(path):
    """Comprueba que cada conector del fzp exista en cada SVG y que los buses sean validos."""
    with zipfile.ZipFile(path) as z:
        names = z.namelist()
        root = ET.fromstring(z.read([n for n in names if n.endswith(".fzp")][0]))
        ids = {}
        for n in names:
            if n.startswith("svg."):
                r = ET.fromstring(z.read(n))
                ids[n.split(".")[1]] = [e.get("id") for e in r.iter() if e.get("id")]
    errs = []
    for view, lst in ids.items():
        dup = {x for x in lst if lst.count(x) > 1}
        if dup:
            errs.append(f"ids repetidos en {view}: {sorted(dup)[:5]}")
    ids = {v: set(l) for v, l in ids.items()}
    cids = set()
    for c in root.iter("connector"):
        cid = c.get("id")
        cids.add(cid)
        for p in c.iter("p"):
            view = {"breadboard": "breadboard", "schematic": "schematic",
                    "copper0": "pcb", "copper1": "pcb"}[p.get("layer")]
            if p.get("svgId") not in ids[view]:
                errs.append(f"{p.get('svgId')} falta en {view}")
            if p.get("terminalId") and p.get("terminalId") not in ids[view]:
                errs.append(f"{p.get('terminalId')} falta en {view}")
    for m in root.iter("nodeMember"):
        if m.get("connectorId") not in cids:
            errs.append(f"bus con conector inexistente {m.get('connectorId')}")
    for view, layer in (("breadboard", "breadboard"), ("schematic", "schematic"),
                        ("pcb", "copper0"), ("pcb", "silkscreen"), ("icon", "icon")):
        if layer not in ids[view]:
            errs.append(f"capa {layer} falta en {view}")
    return len(cids), errs


# ==========================================================================
# Raspberry Pi 4 Model B (datasheet RP-008341-DS rel. 1.1, figura 1 y figura 3)
# ==========================================================================
def M(mm):
    return mm * 39.3701


# J8: (pin) -> (nombre, GPIO BCM o None)
RPI_J8 = {1: "3V3", 2: "5V", 3: 2, 4: "5V", 5: 3, 6: "GND", 7: 4, 8: 14, 9: "GND", 10: 15,
          11: 17, 12: 18, 13: 27, 14: "GND", 15: 22, 16: 23, 17: "3V3", 18: 24, 19: 10, 20: "GND",
          21: 9, 22: 25, 23: 11, 24: 8, 25: "GND", 26: 7, 27: 0, 28: 1, 29: 5, 30: "GND",
          31: 6, 32: 12, 33: 13, 34: "GND", 35: 19, 36: 16, 37: 26, 38: 20, 39: "GND", 40: 21}
# funcion por defecto / ALT0 (tabla 5 del datasheet)
RPI_FN = {0: "ID_SD", 1: "ID_SC", 2: "SDA1", 3: "SCL1", 4: "GPCLK0", 5: "GPCLK1", 6: "GPCLK2",
          7: "SPI0_CE1", 8: "SPI0_CE0", 9: "SPI0_MISO", 10: "SPI0_MOSI", 11: "SPI0_SCLK",
          12: "PWM0", 13: "PWM1", 14: "TXD0", 15: "RXD0", 18: "PCM_CLK", 19: "PCM_FS",
          20: "PCM_DIN", 21: "PCM_DOUT"}
RPI_NOTE = {14: "UART0 TX (consola /dev/serial0): va al RX del nodo (PA09)",
            15: "UART0 RX (consola /dev/serial0): va al TX del nodo (PA08)",
            0: "Reservado para la EEPROM de identificacion de HAT: no usar",
            1: "Reservado para la EEPROM de identificacion de HAT: no usar"}


def rpi_pin_xy(n):
    """Pin n del J8 (2x20, 2,54 mm). Centro del header en (32,5 ; 3,5) mm.
    Pin 1 a la izquierda en la fila interna; pares en la fila del borde."""
    col = (n - 1) // 2
    x = M(32.5) + (col - 9.5) * 100
    y = M(3.5) + (50 if n % 2 else -50)
    return x, y


def rpi4():
    mid = "WiLink_RaspberryPi_4_ModelB_v2"
    files = files_for("wilink_rpi4b")
    W, H = M(85), M(56)
    defs = (COMMON_DEFS
            + lin_grad("rpcb", "#23a047", "#147a32")
            + lin_grad("icbody", "#2a2a2a", "#141414")
            + lin_grad("lid", "#e9e4d8", "#b9b2a1")
            + lin_grad("usb3", "#2f7de1", "#1b4fa0")
            + lin_grad("hdmi", "#f6d77a", "#c99a2e"))
    b = []
    conns = []

    def new(name, desc, **kw):
        cid = f"connector{len(conns)}"
        d = {"id": cid, "name": name, "desc": desc}
        d.update(kw)
        conns.append(d)
        return cid

    def mr(x0, y0, x1, y1, fill, rx=0, stroke="none", sw=0, extra=""):
        return rect2(M(x0), M(y0), M(x1), M(y1), fill, rx, stroke, sw, extra)

    import random
    rng = random.Random(4)
    SILK = "#f2f4ee"

    def grad(gid, stops, x2=0, y2=1):
        st = "".join(f'<stop offset="{o}" stop-color="{c}"/>' for o, c in stops)
        return f'<linearGradient id="{gid}" x1="0" y1="0" x2="{x2}" y2="{y2}">{st}</linearGradient>'

    defs += (grad("rpcb2", [(0, "#2aa651"), (0.55, "#1e8f42"), (1, "#167a36")], 1, 1)
             + grad("lid2", [(0, "#f4f1e8"), (0.45, "#cfc8b7"), (0.7, "#e6e0d2"), (1, "#b4ad9c")], 1, 1)
             + grad("metD", [(0, "#f7f8f9"), (0.35, "#c3c8cd"), (0.6, "#eceef0"), (1, "#9aa1a8")], 1, 1)
             + grad("metV", [(0, "#f2f4f6"), (0.5, "#c5cacf"), (1, "#8e959c")])
             + grad("gpin", [(0, "#fff2c0"), (0.4, "#e3b54d"), (1, "#a77a22")], 1, 1)
             + grad("gold2", [(0, "#fbe7a6"), (0.5, "#d9a93e"), (1, "#b07f22")], 1, 1)
             + grad("chipD", [(0, "#2e2e2e"), (1, "#121212")], 1, 1)
             + grad("jack", [(0, "#303030"), (1, "#0b0b0b")], 1, 0)
             + grad("blue3", [(0, "#4a93f0"), (1, "#1c4f9e")]))

    def mm(x0, y0, x1, y1, fill, rx=0, stroke="none", sw=0, extra=""):
        return rect2(M(x0), M(y0), M(x1), M(y1), fill, rx, stroke, sw, extra)

    def silk_box(x0, y0, x1, y1, sw=4):
        return mm(x0, y0, x1, y1, "none", stroke=SILK, sw=sw, extra=' opacity="0.85"')

    def lines_text(cx, cy, lines, size, fill, rot=None, family=FONT, weight="normal", gap=1.25):
        out = []
        n = len(lines)
        for i, s in enumerate(lines):
            off = (i - (n - 1) / 2) * size * gap
            if rot == -90:
                out.append(text(cx + off, cy, s, size, fill, "middle", weight, family, rot=-90))
            elif rot == 90:
                out.append(text(cx - off, cy, s, size, fill, "middle", weight, family, rot=90))
            else:
                out.append(text(cx, cy + off + size * 0.35, s, size, fill, "middle", weight, family))
        return "".join(out)

    def smd(xc, yc, w, h, kind, vertical=False):
        """Pasivo SMD en mm: c = condensador (beige), r = resistencia (negra), l = ferrita."""
        if vertical:
            w, h = h, w
        body = {"c": "#c9a77a", "r": "#1d1d1d", "l": "#3b3b3b", "y": "#d8c08a"}[kind]
        x0, y0, x1, y1 = xc - w / 2, yc - h / 2, xc + w / 2, yc + h / 2
        out = mm(x0, y0, x1, y1, body, rx=2)
        e = 0.22 * (h if vertical else w)
        if vertical:
            out += mm(x0, y0, x1, y0 + e, "url(#metV)") + mm(x0, y1 - e, x1, y1, "url(#metV)")
        else:
            out += mm(x0, y0, x0 + e, y1, "url(#metV)") + mm(x1 - e, y0, x1, y1, "url(#metV)")
        if kind == "r" and w > 1.2:
            out += text(M(xc), M(yc) + 7, "103", 18, "#d9d9d9", "middle")
        return out

    def sot(xc, yc, w=1.6, h=1.0, rot=0):
        out = [mm(xc - w / 2, yc - h / 2, xc + w / 2, yc + h / 2, "url(#chipD)", rx=3)]
        for k in (-1, 0, 1):
            out.append(mm(xc + k * w / 3 - 0.12, yc - h / 2 - 0.35, xc + k * w / 3 + 0.12, yc - h / 2, "#c9ccd0"))
        for k in (-1, 1):
            out.append(mm(xc + k * w / 3 - 0.12, yc + h / 2, xc + k * w / 3 + 0.12, yc + h / 2 + 0.35, "#c9ccd0"))
        g = "".join(out)
        if rot:
            g = f'<g transform="rotate({rot} {f1(M(xc))} {f1(M(yc))})">{g}</g>'
        return g

    def qfn(x0, y0, x1, y1, lines, size, rot=None, dot=True):
        out = [mm(x0 - 0.25, y0 - 0.25, x1 + 0.25, y1 + 0.25, "#9aa0a6", rx=4),
               mm(x0, y0, x1, y1, "url(#chipD)", rx=4, stroke="#000", sw=3)]
        n = max(3, int((x1 - x0) / 0.5))
        for i in range(n):
            xx = x0 + (i + 0.5) * (x1 - x0) / n
            out.append(mm(xx - 0.1, y0 - 0.25, xx + 0.1, y0 + 0.15, "#d4d7da"))
            out.append(mm(xx - 0.1, y1 - 0.15, xx + 0.1, y1 + 0.25, "#d4d7da"))
        n = max(3, int((y1 - y0) / 0.5))
        for i in range(n):
            yy = y0 + (i + 0.5) * (y1 - y0) / n
            out.append(mm(x0 - 0.25, yy - 0.1, x0 + 0.15, yy + 0.1, "#d4d7da"))
            out.append(mm(x1 - 0.15, yy - 0.1, x1 + 0.25, yy + 0.1, "#d4d7da"))
        if dot:
            out.append(circle(M(x0 + 0.7), M(y0 + 0.7), M(0.22), "#4a4a4a"))
        out.append(lines_text(M((x0 + x1) / 2), M((y0 + y1) / 2), lines, size, "#9ea3a8", rot, MONO))
        return "".join(out)

    occ = []          # zonas ocupadas (mm) para no poner pasivos encima

    def busy(*r):
        occ.append(r)

    # ---------- placa ----------
    b.append(rect(26, 34, W, H, "#000000", rx=M(3), extra=' opacity="0.28"'))
    b.append(rect(0, 0, W, H, "url(#rpcb2)", rx=M(3), stroke="#11652c", sw=10))
    b.append(rect(14, 14, W - 28, H - 28, "none", rx=M(2.6), stroke="#3cbc63", sw=5, extra=' opacity="0.55"'))
    # pistas y vias (decorativas, bajo la mascara)
    dirs = [(1, 0), (0, 1), (-1, 0), (0, -1), (0.7071, 0.7071), (0.7071, -0.7071),
            (-0.7071, 0.7071), (-0.7071, -0.7071)]
    vias = []
    for t in range(70):
        x, y = rng.uniform(4, 80), rng.uniform(10, 52)
        pts = [(x, y)]
        d = rng.choice(dirs[:4])
        for seg in range(rng.randint(2, 5)):
            ln = rng.uniform(1.5, 7.5)
            x = min(83.5, max(1.5, x + d[0] * ln))
            y = min(54.5, max(9.5, y + d[1] * ln))
            pts.append((x, y))
            d = rng.choice(dirs)
        wd = rng.choice((5, 6, 6, 7, 9, 14))
        p = " ".join(f"{f1(M(px))},{f1(M(py))}" for px, py in pts)
        b.append(f'<polyline points="{p}" fill="none" stroke="#3fbf66" stroke-width="{wd}" '
                 f'stroke-linejoin="round" stroke-linecap="round" opacity="0.38"/>')
        vias.append(pts[-1])
        if rng.random() < 0.5:
            vias.append(pts[0])
    for k in range(10):                               # pistas paralelas (buses)
        x0_ = 38 + k * 0.55
        b.append(f'<polyline points="{f1(M(x0_))},{f1(M(31.5))} {f1(M(x0_))},{f1(M(33.5 + k * 0.2))} '
                 f'{f1(M(x0_ + 6))},{f1(M(39.5 + k * 0.2))} {f1(M(52))},{f1(M(39.5 + k * 0.2))}" fill="none" '
                 f'stroke="#3fbf66" stroke-width="6" opacity="0.4"/>')
    for (vx, vy) in vias:
        b.append(circle(M(vx), M(vy), 12, "#2fa555", "#6fd28a", 4, extra=' opacity="0.85"'))
        b.append(circle(M(vx), M(vy), 4.5, "#0f5a26"))
    # antena del Wi-Fi impresa en el borde izquierdo
    zz = []
    for i in range(7):
        y = 7.0 + i * 1.5
        zz += [(0.9, y), (5.6, y), (5.6, y + 0.75), (0.9, y + 0.75)]
    b.append('<polyline points="' + " ".join(f"{f1(M(px))},{f1(M(py))}" for px, py in zz)
             + '" fill="none" stroke="#4cc673" stroke-width="9" opacity="0.6"/>')
    busy(0.3, 6.0, 6.2, 18.4)
    # agujeros de montaje M2,5 con anillo dorado y vias alrededor
    for (hx, hy) in ((3.5, 3.5), (61.5, 3.5), (3.5, 52.5), (61.5, 52.5)):
        b.append(circle(M(hx), M(hy), M(3.05), "#e7dc96", "#c4b65f", 6))
        b.append(circle(M(hx), M(hy), M(2.2), "none", "#d6c97a", 4))
        for a in range(8):
            ang = math.radians(a * 45 + 22.5)
            b.append(circle(M(hx + 2.62 * math.cos(ang)), M(hy + 2.62 * math.sin(ang)), 7, "#b9aa55"))
        b.append(circle(M(hx), M(hy), M(1.375), "#f3f4ef", "#bdb27a", 3))
        busy(hx - 3.3, hy - 3.3, hx + 3.3, hy + 3.3)

    # ---------- blindaje Wi-Fi / Bluetooth ----------
    b.append(mm(6.4, 8.4, 17.5, 19.9, "url(#metD)", rx=10, stroke="#868d94", sw=5))
    b.append(mm(7.0, 9.0, 16.9, 19.3, "none", rx=6, stroke="#f9fafb", sw=4, extra=' opacity="0.8"'))
    b.append(mm(7.6, 9.6, 16.3, 18.7, "none", rx=4, stroke="#a7aeb5", sw=3))
    for i in range(4):
        for j in range(4):
            b.append(circle(M(8.6 + i * 2.4), M(10.6 + j * 2.4), 9, "#aab1b8"))
    b.append(f'<polygon points="{f1(M(6.6))},{f1(M(8.6))} {f1(M(11))},{f1(M(8.6))} {f1(M(6.6))},{f1(M(13))}" '
             f'fill="#ffffff" opacity="0.35"/>')
    busy(6.0, 8.0, 18.0, 20.3)

    # ---------- SoC BCM2711 ----------
    b.append(silk_box(21.3, 15.8, 37.1, 31.0))
    b.append(mm(21.8, 16.2, 36.6, 30.6, "#2a3a2f", rx=10))
    b.append(mm(22.4, 16.8, 36.0, 30.0, "url(#lid2)", rx=26, stroke="#8a836f", sw=5))
    b.append(mm(23.3, 17.7, 35.1, 29.1, "none", rx=18, stroke="#a79f8a", sw=4))
    b.append(f'<polygon points="{f1(M(22.6))},{f1(M(22.0))} {f1(M(27.8))},{f1(M(16.9))} '
             f'{f1(M(31.0))},{f1(M(16.9))} {f1(M(22.6))},{f1(M(25.3))}" fill="#ffffff" opacity="0.22"/>')
    b.append(lines_text(M(29.6), M(23.4), ["BROADCOM®", "BCM2711ZPKFSB06B0T", "TE1903     B3", "6863-04 B3 W"],
                        44, "#6a6353", rot=-90, family=MONO))
    b.append(circle(M(24.4), M(28.4), 15, "#6a6353"))
    busy(21.0, 15.4, 37.5, 31.4)

    # ---------- LPDDR4 ----------
    b.append(silk_box(39.3, 15.8, 51.0, 31.0))
    b.append(mm(40.0, 16.2, 50.3, 30.6, "url(#chipD)", rx=10, stroke="#000", sw=4))
    b.append(mm(40.3, 16.5, 50.0, 30.3, "none", rx=8, stroke="#3c3c3c", sw=3))
    b.append(circle(M(41.2), M(17.5), 20, "#3a3a3a"))
    b.append(lines_text(M(45.6), M(22.0), ["D9WHV", "9FD77"], 80, "#7d8187", rot=90, family=MONO))
    b.append(f'<ellipse cx="{f1(M(44.0))}" cy="{f1(M(27.5))}" rx="{f1(M(1.9))}" ry="{f1(M(1.3))}" '
             f'fill="none" stroke="#7d8187" stroke-width="7"/>')
    b.append(text(M(44.0), M(28.0), "m", 70, "#7d8187", "middle", "bold"))
    busy(39.0, 15.4, 51.4, 31.4)

    # ---------- chips de la derecha ----------
    b.append(silk_box(55.5, 14.7, 62.3, 21.5, 3))
    b.append(qfn(55.9, 15.1, 61.9, 21.1, ["BCM54213PE", "B1KMLG P21", "TA1908 P21"], 20))
    busy(55.2, 14.4, 62.6, 21.8)
    b.append(silk_box(55.0, 27.5, 64.6, 36.8, 3))
    b.append(qfn(55.4, 27.9, 64.2, 36.4, [], 20))
    b.append(text(M(59.8), M(31.0), "VL805-Q6", 34, "#9ea3a8", "middle", family=MONO))
    b.append(text(M(59.8), M(32.4), "A1943Y4000", 28, "#9ea3a8", "middle", family=MONO))
    b.append(text(M(59.8), M(35.0), "VLI", 76, "#a9aeb3", "middle", "bold", extra=' font-style="italic"'))
    busy(54.8, 27.3, 64.8, 37.0)
    # PMIC MaxLinear
    b.append(qfn(7.3, 41.5, 12.5, 46.5, [], 18))
    b.append(text(M(9.9), M(43.3), "MxL", 44, "#a9aeb3", "middle", "bold"))
    b.append(text(M(9.9), M(44.6), "MXL7704-R4", 20, "#9ea3a8", "middle", family=MONO))
    b.append(text(M(9.9), M(45.6), "F3W01 1905", 20, "#9ea3a8", "middle", family=MONO))
    busy(6.8, 41.0, 13.0, 47.0)
    # inductor R47 y diodo grande
    b.append(mm(13.0, 37.9, 16.8, 42.0, "#3a3a3a", rx=26, stroke="#1b1b1b", sw=4))
    b.append(circle(M(14.9), M(39.95), M(1.45), "#454545"))
    b.append(text(M(14.9), M(40.45), "R47", 48, "#b9bdc1", "middle", "bold"))
    busy(12.6, 37.5, 17.2, 42.4)
    b.append(mm(18.4, 45.2, 21.8, 49.2, "url(#chipD)", rx=4))
    b.append(mm(18.4, 44.6, 21.8, 45.4, "url(#metV)") + mm(18.4, 49.0, 21.8, 49.8, "url(#metV)"))
    b.append(lines_text(M(20.1), M(47.2), ["KE", "BJ617"], 24, "#8d9399", family=MONO))
    busy(18.0, 44.2, 22.2, 50.2)
    # condensador de tantalio "100" junto al RJ45
    b.append(mm(64.8, 19.8, 68.4, 25.8, "url(#chipD)", rx=6))
    b.append(mm(64.8, 19.4, 68.4, 20.2, "url(#metV)") + mm(64.8, 25.4, 68.4, 26.2, "url(#metV)"))
    b.append(lines_text(M(66.6), M(22.8), ["100", "910P9 J"], 30, "#9ea3a8", rot=-90, family=MONO))
    busy(64.4, 19.0, 68.8, 26.6)
    # cristal de 25 MHz
    b.append(mm(60.0, 37.8, 63.4, 40.0, "url(#metD)", rx=10, stroke="#868d94", sw=3))
    b.append(lines_text(M(61.7), M(38.9), ["AEL25.00", "1119"], 20, "#5c636a", family=MONO, gap=1.1))
    busy(59.6, 37.4, 63.8, 40.4)
    # transistores / reguladores pequenos
    for (x, y, r) in ((64.4, 13.6, 45), (64.8, 17.0, 45), (9.0, 38.2, 0), (5.6, 41.0, 90), (52.0, 39.4, 0),
                      (57.0, 42.4, 0), (63.0, 44.0, 90), (19.4, 33.6, 0), (32.2, 49.7, 0)):
        b.append(sot(x, y, rot=r))
        busy(x - 1.2, y - 1.2, x + 1.2, y + 1.2)
    b.append(qfn(51.2, 41.6, 53.6, 44.0, [], 14))
    busy(50.8, 41.2, 54.0, 44.4)
    b.append(qfn(57.6, 45.4, 59.8, 48.4, [], 14))
    busy(57.2, 45.0, 60.2, 48.8)

    # ---------- LEDs ACT / PWR ----------
    for (y, col, lab) in ((44.2, "#49e06b", "ACT"), (48.2, "#ff4747", "PWR")):
        b.append(mm(0.55, y - 0.85, 1.75, y + 0.85, "#f4f2ea", rx=3))
        b.append(mm(0.75, y - 0.55, 1.55, y + 0.55, col, rx=3))
        b.append(circle(M(1.15), M(y), M(1.4), col, extra=' opacity="0.22"'))
    b.append(text(M(2.5), M(41.8), "ACT", 34, SILK, "middle", family=MONO, rot=-90))
    b.append(text(M(5.6), M(49.6), "PWR", 34, SILK, "middle", family=MONO))
    busy(0.0, 40.0, 6.6, 50.2)

    # ---------- FPC: DISPLAY (J4) y CAMERA (J3) ----------
    for (x0, x1, y0, y1, lab, ref, lx, ry) in ((2.0, 4.8, 17.3, 39.7, "DISPLAY", "J4", 7.6, 16.6),
                                               (45.6, 48.4, 33.9, 56.3, "CAMERA", "J3", 43.4, 33.2)):
        n = int((y1 - y0 - 1.6) / 0.5)
        for i in range(n):
            yy = y0 + 0.8 + i * 0.5
            b.append(mm(x0 - 0.6, yy - 0.1, x0, yy + 0.1, "url(#gold2)"))
            b.append(mm(x1, yy - 0.1, x1 + 0.6, yy + 0.1, "url(#gold2)"))
        b.append(mm(x0, y0, x1, y1, "url(#jack)", rx=6, stroke="#000", sw=3))
        b.append(mm(x0 + 0.5, y0 + 0.6, x1 - 1.0, y1 - 0.6, "#e7dcbf", rx=3))
        b.append(mm(x1 - 0.9, y0 + 0.3, x1 - 0.3, y1 - 0.3, "#3a3a3a", rx=3))
        for i in range(n):
            yy = M(y0 + 0.8 + i * 0.5)
            b.append(line(M(x0 + 0.6), yy, M(x1 - 1.1), yy, "#c4b083", 4))
        b.append(text(M(lx), M((y0 + y1) / 2), lab, 54, SILK, "middle", family=MONO, rot=-90))
        b.append(text(M(x0), M(ry), ref, 36, SILK, "start", family=MONO))
        busy(x0 - 0.8, y0 - 1.0, x1 + 0.8, y1 + 0.3)
        busy(lx - 1.0, (y0 + y1) / 2 - 5, lx + 0.8, (y0 + y1) / 2 + 5)

    # ---------- J2 (RUN / GLOBAL_EN) y J14 (PoE) ----------
    b.append(silk_box(8.2, 34.4, 15.8, 37.0, 4))
    for x in (9.5, 12.0, 14.5):
        b.append(circle(M(x), M(35.7), 36, "url(#copper)", "#9a5a1e", 4) + circle(M(x), M(35.7), 17, "#2a170a"))
    b.append(text(M(9.6), M(33.6), "RUN", 34, SILK, "middle", family=MONO))
    b.append(text(M(14.4), M(33.6), "GLOBAL_EN", 34, SILK, "middle", family=MONO))
    b.append(text(M(16.4), M(36.3), "J2", 34, SILK, "start", family=MONO))
    busy(8.0, 32.4, 17.8, 37.2)
    b.append(mm(59.4, 7.0, 64.4, 12.0, "url(#jack)", rx=6, stroke="#000", sw=3))
    for (x, y) in ((60.65, 8.25), (63.15, 8.25), (60.65, 10.75), (63.15, 10.75)):
        b.append(mm(x - 0.95, y - 0.95, x + 0.95, y + 0.95, "#1f1f1f", rx=3))
        b.append(rect(M(x) - 13, M(y) - 13, 26, 26, "url(#gpin)", rx=3))
    b.append(text(M(64.6), M(6.4), "J14", 34, SILK, "middle", family=MONO))
    b.append(text(M(58.5), M(9.5), "PoE", 34, SILK, "middle", family=MONO, rot=-90))
    busy(57.6, 5.6, 65.4, 12.4)

    # ---------- serigrafia y logos ----------
    b.append(text(M(40.6), M(10.3), "Raspberry Pi 4 Model B", 66, SILK, "middle", family=MONO))
    b.append(text(M(40.6), M(12.9), "©Raspberry Pi 2018", 62, SILK, "middle", family=MONO))
    busy(27.5, 8.6, 53.8, 13.4)
    b.append(silk_box(18.4, 8.6, 21.6, 10.2, 4))
    b.append(text(M(20.0), M(9.85), "GPIO", 32, SILK, "middle", family=MONO))
    b.append(text(M(4.9), M(8.4), "J8", 34, SILK, "middle", family=MONO))
    busy(18.0, 8.2, 22.0, 10.6)
    busy(3.8, 7.2, 6.0, 8.8)
    b.append(text(M(72.4), M(1.6), "J10", 32, SILK, "middle", family=MONO))
    b.append(text(M(79.4), M(1.6), "ETHERNET", 32, SILK, "middle", family=MONO))
    # logo de la frambuesa
    lx, ly = M(15.0), M(26.4)
    leaf = (f'M{f1(lx-8)},{f1(ly-118)} C{f1(lx-60)},{f1(ly-175)} {f1(lx-150)},{f1(ly-170)} {f1(lx-175)},{f1(ly-150)} '
            f'C{f1(lx-150)},{f1(ly-110)} {f1(lx-70)},{f1(ly-95)} {f1(lx-8)},{f1(ly-118)} Z '
            f'M{f1(lx+8)},{f1(ly-118)} C{f1(lx+60)},{f1(ly-175)} {f1(lx+150)},{f1(ly-170)} {f1(lx+175)},{f1(ly-150)} '
            f'C{f1(lx+150)},{f1(ly-110)} {f1(lx+70)},{f1(ly-95)} {f1(lx+8)},{f1(ly-118)} Z')
    b.append(f'<path d="{leaf}" fill="none" stroke="{SILK}" stroke-width="11" stroke-linejoin="round"/>')
    berry = (f'M{f1(lx)},{f1(ly-105)} C{f1(lx+70)},{f1(ly-112)} {f1(lx+128)},{f1(ly-80)} {f1(lx+132)},{f1(ly-25)} '
             f'C{f1(lx+140)},{f1(ly+30)} {f1(lx+120)},{f1(ly+75)} {f1(lx+80)},{f1(ly+120)} '
             f'C{f1(lx+50)},{f1(ly+152)} {f1(lx+20)},{f1(ly+165)} {f1(lx)},{f1(ly+165)} '
             f'C{f1(lx-20)},{f1(ly+165)} {f1(lx-50)},{f1(ly+152)} {f1(lx-80)},{f1(ly+120)} '
             f'C{f1(lx-120)},{f1(ly+75)} {f1(lx-140)},{f1(ly+30)} {f1(lx-132)},{f1(ly-25)} '
             f'C{f1(lx-128)},{f1(ly-80)} {f1(lx-70)},{f1(ly-112)} {f1(lx)},{f1(ly-105)} Z')
    b.append(f'<path d="{berry}" fill="none" stroke="{SILK}" stroke-width="12"/>')
    for (dx, dy, r) in ((-48, -58, 34), (48, -58, 34), (-86, 0, 30), (0, -8, 36), (86, 0, 30),
                        (-48, 52, 34), (48, 52, 34), (0, 108, 32), (-70, 104, 22), (70, 104, 22)):
        b.append(circle(lx + dx, ly + dy, r, "none", SILK, 9))
    busy(10.0, 20.5, 20.2, 32.0)
    # FCC / IC / CE / FC / Made in the UK / HDMI
    b.append(text(M(20.6), M(36.0), "FCC ID: 2ABCB-RPI4B", 52, SILK, "start", family=MONO))
    b.append(text(M(20.6), M(38.0), "IC: 20953-RPI4B", 52, SILK, "start", family=MONO))
    busy(20.2, 34.4, 37.0, 38.6)
    cx_, cy_ = M(39.4), M(36.6)                        # marca CE
    for k, ox in enumerate((-58, 62)):
        r_ = 62
        a0, a1 = math.radians(50), math.radians(310)
        px0, py0 = cx_ + ox + r_ * math.cos(a0), cy_ - r_ * math.sin(a0)
        px1, py1 = cx_ + ox + r_ * math.cos(a1), cy_ - r_ * math.sin(a1)
        b.append(f'<path d="M{f1(px0)},{f1(py0)} A{r_},{r_} 0 1 0 {f1(px1)},{f1(py1)}" fill="none" '
                 f'stroke="{SILK}" stroke-width="20"/>')
        if k == 1:
            b.append(line(cx_ + ox - 52, cy_, cx_ + ox + 30, cy_, SILK, 20))
    busy(36.8, 34.0, 42.4, 39.4)
    b.append(text(M(25.0), M(43.4), "FC", 150, SILK, "middle", "bold"))
    b.append(text(M(35.4), M(41.8), "Made in the UK", 52, SILK, "middle", family=MONO))
    busy(22.0, 39.0, 44.0, 43.8)
    b.append(text(M(33.2), M(47.6), "HDMI", 150, SILK, "middle", "bold", extra=' letter-spacing="6"'))
    busy(24.6, 43.8, 41.8, 48.2)

    # ---------- puertos ----------
    ports = []
    # Ethernet RJ45 (J10)
    b.append(mm(66.4, 3.6, 67.4, 5.0, "url(#metV)") + mm(66.4, 15.5, 67.4, 16.9, "url(#metV)"))
    b.append(mm(67.2, 2.3, 87.6, 18.2, "url(#metD)", rx=14, stroke="#757c83", sw=6))
    b.append(mm(68.0, 3.1, 86.8, 17.4, "none", rx=10, stroke="#f7f8f9", sw=4, extra=' opacity="0.7"'))
    b.append(mm(85.6, 3.0, 87.6, 17.5, "#5a6066", rx=6))
    b.append(mm(86.2, 4.6, 87.6, 15.9, "#1e2124", rx=4))
    for (yy, col) in ((4.0, "#ffb300"), (16.5, "#46d160")):
        b.append(mm(86.4, yy - 0.5, 87.4, yy + 0.5, col, rx=3))
    b.append(lines_text(M(77.4), M(10.25), ["Trxcom®", "TRJG0926HENL", "China K 1904"], 66, "#9aa1a8",
                        rot=-90, family=FONT, weight="bold"))
    b.append(text(M(83.4), M(10.25), "UL us", 40, "#9aa1a8", "middle", "bold", rot=-90))
    ports.append(("ETHERNET", "Ethernet Gigabit (RJ45, J10). Admite PoE con el PoE HAT", 87.6, 10.25))
    busy(66.0, 1.0, 88.0, 18.8)
    # USB 3.0 (azul) y USB 2.0: bloques de dos puertos apilados
    for (yc, kind, lab) in ((29.0, "usb3", "USB 3.0"), (47.0, "usb2", "USB 2.0")):
        for ty in (yc - 6.2, yc + 5.0):
            b.append(mm(69.2, ty, 70.4, ty + 1.2, "url(#metV)"))
        b.append(mm(70.2, yc - 7.4, 87.9, yc + 7.4, "url(#metD)", rx=10, stroke="#757c83", sw=6))
        b.append(mm(71.0, yc - 6.6, 86.9, yc + 6.6, "none", rx=8, stroke="#f7f8f9", sw=4, extra=' opacity="0.65"'))
        for dy in (-3.4, 3.4):
            b.append(mm(73.0, yc + dy - 0.5, 75.6, yc + dy + 0.5, "#8e959c", rx=3))
        b.append(mm(80.6, yc - 6.4, 87.9, yc + 6.4, "#41474d", rx=6))
        for dy in (-3.3, 3.3):
            b.append(mm(81.4, yc + dy - 2.5, 87.9, yc + dy + 2.5, "#16181a", rx=4))
            fill = "url(#blue3)" if kind == "usb3" else "#2a2a2a"
            b.append(mm(82.8, yc + dy - 1.6, 87.9, yc + dy - 0.2, fill, rx=3))
            for k in range(4 if kind == "usb2" else 5):
                b.append(mm(83.4 + k * 0.9, yc + dy + 0.3, 83.8 + k * 0.9, yc + dy + 1.1, "url(#gold2)"))
        b.append(text(M(76.6), M(yc + 0.55), lab, 44, "#7b8288", "middle", "bold"))
        for k, dy in (("A", -3.3), ("B", 3.3)):
            ports.append((f"{lab} {k}", f"Puerto {lab} ({'superior' if k == 'A' else 'inferior'} del bloque)",
                          87.9, yc + dy))
        busy(69.0, yc - 8.0, 88.0, yc + 8.0)
    # USB-C de alimentacion (J1)
    b.append(mm(6.2, 50.2, 7.0, 51.6, "url(#metV)") + mm(15.8, 50.2, 16.6, 51.6, "url(#metV)"))
    b.append(mm(6.8, 49.5, 16.0, 57.8, "url(#metD)", rx=M(2.0), stroke="#757c83", sw=5))
    b.append(mm(7.4, 50.1, 15.4, 53.6, "none", rx=M(1.4), stroke="#f7f8f9", sw=4, extra=' opacity="0.7"'))
    b.append(mm(7.8, 54.4, 15.0, 57.4, "#141414", rx=M(1.4)))
    b.append(mm(9.0, 55.5, 13.8, 56.3, "#5b5f63", rx=6))
    b.append(text(M(17.6), M(53.6), "POWER IN", 40, SILK, "middle", family=MONO, rot=-90))
    ports.append(("USB-C 5V", "Alimentacion USB-C 5 V / 3 A (POWER IN)", 11.4, 57.8))
    busy(5.8, 48.8, 18.6, 58.2)
    # micro-HDMI (J6 y J13)
    for xc, lab, ref in ((26.2, "HDMI0", "J6"), (39.5, "HDMI1", "J13")):
        b.append(mm(xc - 4.3, 50.6, xc - 3.5, 52.0, "url(#gold2)") + mm(xc + 3.5, 50.6, xc + 4.3, 52.0, "url(#gold2)"))
        b.append(mm(xc - 3.6, 49.4, xc + 3.6, 58.2, "url(#gold2)", rx=8, stroke="#8a6517", sw=5))
        b.append(mm(xc - 3.0, 50.0, xc + 3.0, 54.0, "none", rx=6, stroke="#fff1bf", sw=4, extra=' opacity="0.7"'))
        for k in range(3):
            b.append(mm(xc - 2.2 + k * 1.7, 50.6, xc - 1.6 + k * 1.7, 51.4, "#9b7420"))
        b.append(mm(xc - 2.9, 55.2, xc + 2.9, 58.2, "#191919", rx=5))
        b.append(f'<polygon points="{f1(M(xc-2.2))},{f1(M(55.9))} {f1(M(xc+2.2))},{f1(M(55.9))} '
                 f'{f1(M(xc+1.6))},{f1(M(57.4))} {f1(M(xc-1.6))},{f1(M(57.4))}" fill="#3a3a3a"/>')
        b.append(text(M(xc - 4.9), M(53.6), lab, 40, SILK, "middle", family=MONO, rot=-90))
        b.append(text(M(xc - 2.6), M(48.6), ref, 34, SILK, "middle", family=MONO))
        ports.append((lab, f"Salida micro-HDMI {lab[-1]} (hasta 4Kp60)", xc, 58.2))
        busy(xc - 5.6, 47.8, xc + 4.6, 58.6)
    # jack A/V (J7)
    b.append(mm(50.6, 44.0, 58.2, 56.2, "url(#jack)", rx=8, stroke="#000", sw=4))
    b.append(mm(51.4, 44.6, 57.4, 50.6, "url(#metD)", rx=6, stroke="#757c83", sw=3))
    b.append(mm(53.6, 44.6, 55.2, 47.0, "#1a1a1a", rx=4))
    b.append(mm(51.8, 55.4, 57.0, 59.3, "url(#jack)", rx=M(1.2), stroke="#000", sw=3))
    b.append(mm(51.8, 56.2, 57.0, 56.9, "#4a4a4a"))
    b.append(circle(M(54.4), M(52.8), M(1.6), "#1a1a1a", "#3a3a3a", 4))
    b.append(text(M(49.6), M(52.8), "A/V", 40, SILK, "middle", family=MONO, rot=-90))
    b.append(text(M(59.4), M(49.6), "J7", 34, SILK, "middle", family=MONO))
    ports.append(("AUDIO/VIDEO", "Jack de 3,5 mm de audio estereo y video compuesto", 54.4, 59.3))
    busy(48.8, 43.4, 60.0, 59.4)

    # ---------- pasivos SMD repartidos ----------
    busy(5.0, 0.0, 60.0, 8.6)                         # header y sus etiquetas
    busy(0.0, 0.0, 85.0, 1.6)
    placed = 0
    for _ in range(4000):
        if placed >= 170:
            break
        x, y = rng.uniform(1.6, 83.4), rng.uniform(2.0, 54.4)
        kind = rng.choice("ccccrrrcl")
        big = rng.random() < 0.25
        w, h = (1.6, 0.8) if big else (1.0, 0.5)
        vert = rng.random() < 0.45
        ww, hh = (h, w) if vert else (w, h)
        r = (x - ww / 2 - 0.25, y - hh / 2 - 0.25, x + ww / 2 + 0.25, y + hh / 2 + 0.25)
        if any(not (r[2] < o[0] or r[0] > o[2] or r[3] < o[1] or r[1] > o[3]) for o in occ):
            continue
        b.append(smd(x, y, w, h, kind, vert))
        busy(*r)
        placed += 1
    # puntos de prueba dorados
    for (x, y) in ((31.6, 50.2), (33.0, 50.2), (19.0, 52.6), (44.0, 31.6), (52.8, 25.2), (6.0, 23.0)):
        b.append(circle(M(x), M(y), 16, "url(#gold2)", "#9b7420", 3))

    for name, desc, px, py in ports:
        cid = new(name, desc, pcb_hybrid=True)
        b.append(rect(M(px) - 16, M(py) - 16, 32, 32, "#000000", extra=f' id="{cid}pin" opacity="0.01"'))

    # ---------- header GPIO J8 (2x20 macho) ----------
    x1, y1 = rpi_pin_xy(1)
    x40, y40 = rpi_pin_xy(40)
    b.append(rect2(x1 - 56, y40 - 56, x40 + 56, y1 + 56, "#0d0d0d", rx=6, stroke="#000", sw=4))
    gpio_ids = {}
    for n in range(1, 41):
        x, y = rpi_pin_xy(n)
        v = RPI_J8[n]
        if isinstance(v, int):
            fn = RPI_FN.get(v, "")
            name = f"GPIO{v}" + (f" {fn}" if fn and v > 1 else "") if v > 1 else fn
            desc = f"J8 pin {n}: GPIO{v}" + (f" - {fn}" if fn else "") + (f". {RPI_NOTE[v]}" if v in RPI_NOTE else "")
        else:
            name = v
            desc = f"J8 pin {n}: " + {"3V3": "3,3 V (max. ~500 mA entre los dos pines)",
                                      "5V": "5 V (directo de la entrada USB-C)", "GND": "Tierra"}[v]
        cid = new(name, desc, type="male", pos=(x, y, n == 1))
        gpio_ids[n] = cid
        b.append(rect(x - 47, y - 47, 94, 94, "#1c1c1c", rx=6, stroke="#050505", sw=3))
        b.append(rect(x - 40, y - 40, 80, 80, "none", rx=5, stroke="#2c2c2c", sw=3))
        b.append(rect(x - 22, y - 22, 44, 44, "url(#gpin)", rx=4, stroke="#8a631a", sw=2, extra=f' id="{cid}pin"'))
        b.append(rect(x - 14, y - 14, 14, 14, "#fff8dc", rx=2, extra=' opacity="0.6"'))
        lab = f"GP{v}" if isinstance(v, int) else v
        if v in (0, 1):
            lab = "ID_SD" if v == 0 else "ID_SC"
        col = {"3V3": "#ff8a8a", "5V": "#ff8a8a", "GND": "#d0d0d0"}.get(v if isinstance(v, str) else "", "#ffffff")
        if n % 2:     # impares: debajo del header (sobre la placa)
            b.append(text(x + 8, y + 72, lab, 24, col, "end", "bold", rot=-90))
        else:         # pares: encima del borde de la placa
            b.append(text(x + 8, y - 72, lab, 24, "#222222" if col == "#ffffff" else
                          {"#ff8a8a": "#c62828", "#d0d0d0": "#555555"}[col], "start", "bold", rot=-90))
    b.append(text(x1 - 78, y1 + 12, "1", 34, SILK, "end", "bold"))

    VX, VY = -60, -260
    VW, VH = M(88.6) - VX, M(60.0) - VY
    bb = svg_doc(VX, VY, VW, VH, '<g id="breadboard">' + "".join(b) + "</g>", defs)
    icon = svg_doc(VX, VY, VW, VH, '<g id="icon">' + "".join(b) + "</g>", defs)

    # ---------- esquematico ----------
    pins = {f"J8-{n}": (gpio_ids[n], str(n)) for n in range(1, 41)}
    port_ids = {c["name"]: c["id"] for c in conns if c.get("pcb_hybrid")}
    for nm, cid in port_ids.items():
        pins[nm] = (cid, "")

    def g(n):
        v = RPI_J8[n]
        return f"GPIO{v}" + (f" / {RPI_FN[v]}" if v in RPI_FN else "")
    left = [("ALIMENTACION", None)] + [(f"J8-{n}", RPI_J8[n]) for n in (1, 17, 2, 4)]
    left += [(None, None), ("TIERRA", None)] + [(f"J8-{n}", "GND") for n in (6, 9, 14, 20, 25, 30, 34, 39)]
    left += [(None, None), ("UART0 (consola)", None), ("J8-8", "GPIO14 / TXD0"), ("J8-10", "GPIO15 / RXD0")]
    left += [(None, None), ("I2C", None), ("J8-3", "GPIO2 / SDA1"), ("J8-5", "GPIO3 / SCL1"),
             ("J8-27", "ID_SD (EEPROM HAT)"), ("J8-28", "ID_SC (EEPROM HAT)")]
    right = [("SPI0", None)] + [(f"J8-{n}", g(n)) for n in (19, 21, 23, 24, 26)]
    right += [(None, None), ("GPIO", None)] + [(f"J8-{n}", g(n)) for n in
                                                (7, 29, 31, 32, 33, 11, 12, 35, 13, 15, 16, 18, 22, 36, 37, 38, 40)]
    right += [(None, None), ("PUERTOS", None)] + [(nm, nm) for nm in port_ids]
    s, bt, bbot = sch_layout(left, right, pins, "Raspberry Pi 4 Model B", "BCM2711 · header GPIO J8 de 40 pines",
                             300, 2100)
    sch = svg_doc(0, 0, 2400, bbot + 150, '<g id="schematic">' + "".join(s) + "</g>")

    # ---------- PCB ----------
    ps = [rect(0, 0, W, H, "none", rx=M(3), stroke="#ffffff", sw=8),
          text(x1 - 70, y1 + 15, "1", 40, "#ffffff", "end"),
          text(M(41.0), M(9.0), "Raspberry Pi 4 B", 60, "#ffffff", "middle"),
          text(M(6.0), M(7.2), "J8", 40, "#ffffff", "middle")]
    for (hx, hy) in ((3.5, 3.5), (61.5, 3.5), (3.5, 52.5), (61.5, 52.5)):
        ps.append(circle(M(hx), M(hy), M(1.375), "none", "#ffffff", 6))
    cu = []
    for c in conns:
        if c.get("pos"):
            x, y, sq = c["pos"]
            cu.append(pcb_tht(c["id"], x, y, square=sq))
        else:
            cu.append(hidden(c["id"], 10, 10))
    pcb = svg_doc(0, 0, W, H, '<g id="silkscreen">' + "".join(ps) + "</g>"
                  '<g id="copper1"><g id="copper0">' + "".join(cu) + "</g></g>")

    by = {}
    for n in range(1, 41):
        if isinstance(RPI_J8[n], str):
            by.setdefault(RPI_J8[n], []).append(gpio_ids[n])
    f = fzp(mid, "Raspberry Pi 4 Model B", "RPi", "microcontroller board (raspberry pi)",
            {"type": "Raspberry Pi 4 Model B", "soc": "BCM2711 (4x Cortex-A72 1,5 GHz)",
             "gpio": "J8 40 pines, logica de 3,3 V (no tolera 5 V)", "power": "5 V / 3 A por USB-C"},
            "Raspberry Pi 4 Model B dibujada a escala 1:1 (85 x 56 mm) segun el datasheet RP-008341-DS "
            "rel. 1.1: agujeros de montaje, header GPIO J8 de 40 pines con el pinout de la figura 3, "
            "puertos USB-C, 2x micro-HDMI, A/V, 2x USB 3.0, 2x USB 2.0 y Ethernet. Los GPIO trabajan a "
            "3,3 V. En WiLink, la consola del nodo va por UART0: GPIO14/TXD0 (pin 8) -> RX del nodo y "
            "GPIO15/RXD0 (pin 10) <- TX del nodo, con GND comun.",
            ["Raspberry Pi", "Raspberry Pi 4", "BCM2711", "GPIO", "WiLink"],
            files, conns, by)
    return build_fzpz("RaspberryPi_4_ModelB.fzpz", mid, f, {
        "breadboard": (files["bb"], bb), "schematic": (files["sch"], sch),
        "pcb": (files["pcb"], pcb), "icon": (files["icon"], icon)})


def kit_montado():
    """FG25-PK6011A completo: BRD4002A con la BRD4270B ya montada en una sola parte.
    Se arma con los dibujos ya generados de las dos placas; los pines P200/P201 dejan de ser
    conectores (la conexion entre placas es interna), asi que no hay nada que alinear."""
    import re
    import xml.etree.ElementTree as ET
    mid = "WiLink_SiLabs_FG25_PK6011A_KitMontado_v1"
    files = files_for("wilink_fg25_pk6011a")
    sv = os.path.join(HERE, "svg")

    def rd(name):
        with open(os.path.join(sv, name), encoding="utf-8") as fh:
            return fh.read()

    with zipfile.ZipFile(os.path.join(HERE, "BRD4002A_ProKit_mainboard.fzpz")) as z:
        mb_fzp = z.read([n for n in z.namelist() if n.endswith(".fzp")][0]).decode("utf-8")
    root = ET.fromstring(mb_fzp)
    conns_el = root.find("connectors")
    quitar = []
    for c in list(conns_el):
        if c.get("name", "").startswith(("P200-", "P201-")):
            quitar.append(c.get("id"))
            conns_el.remove(c)

    def sin_conectores(svg):
        # borra los elementos de P200/P201 (en esquematico/PCB son rectangulos ocultos) y,
        # en protoboard, les quita el id para que queden solo como dibujo
        for cid in quitar:
            svg = re.sub(rf'<rect id="{cid}pin"[^>]*/>', "", svg)
            svg = svg.replace(f' id="{cid}pin"', "")
        return svg

    def partes(svg):
        defs = re.search(r"<defs>(.*?)</defs>", svg, re.S).group(1)
        body = svg[svg.index("</defs>") + 7: svg.rindex("</svg>")]
        return defs, body

    # ---------- protoboard ----------
    mb_defs, mb_body = partes(sin_conectores(rd(f"breadboard_{files_for('wilink_brd4002a')['bb']}")))
    rb_defs, rb_body = partes(rd(f"breadboard_{files_for('wilink_brd4270b')['bb']}"))
    rb_body = rb_body.replace('<g id="breadboard">', "<g>", 1)
    rb_body = re.sub(r' id="connector\d+pin"', "", rb_body)
    for gid in re.findall(r'id="([^"]+)"', rb_defs):      # gradientes de la radio con prefijo propio
        rb_defs = rb_defs.replace(f'id="{gid}"', f'id="rb_{gid}"')
        rb_defs = rb_defs.replace(f"url(#{gid})", f"url(#rb_{gid})")
        rb_body = rb_body.replace(f"url(#{gid})", f"url(#rb_{gid})")
    radio = f'<g transform="translate({RB_X0},{RB_Y0})">{rb_body}</g>'
    mb_body = re.sub(r'<path [^>]*stroke="#19e3ff"[^>]*/>', "", mb_body.rstrip())   # sin guia de montaje
    assert mb_body.endswith("</g>")
    body = mb_body[:-4] + radio + "</g>"            # dentro del grupo "breadboard"
    vb = [float(v) for v in re.search(r'viewBox="([^"]+)"', rd(f"breadboard_{files_for('wilink_brd4002a')['bb']}")).group(1).split()]
    top = RB_Y0 - 560 - 20
    VX, VY, VW, VH = vb[0], top, vb[2], vb[1] + vb[3] - top
    bb = svg_doc(VX, VY, VW, VH, body, mb_defs + rb_defs)
    icon = svg_doc(VX, VY, VW, VH, body.replace('<g id="breadboard">', '<g id="icon">', 1),
                   mb_defs + rb_defs)

    # ---------- esquematico y PCB: los de la placa base sin P200/P201 ----------
    sch = sin_conectores(rd(f"schematic_{files_for('wilink_brd4002a')['sch']}"))
    sch = sch.replace("radio board en P200/P201", "con radio board BRD4270B (EFR32FG25) montada")
    pcb = sin_conectores(rd(f"pcb_{files_for('wilink_brd4002a')['pcb']}"))

    # ---------- fzp ----------
    root.set("moduleId", mid)
    root.find("title").text = "Kit FG25-PK6011A montado (BRD4002A + BRD4270B EFR32FG25)"
    root.find("label").text = "KIT"
    desc = root.find("description")
    if desc is not None:
        desc.text = ("Wireless Pro Kit FG25-PK6011A listo para usar: placa base BRD4002A con la radio "
                     "board BRD4270B (EFR32FG25, 902-928 MHz, +16 dBm, antena SMA) ya montada en P200/P201, "
                     "en una sola parte para no tener que alinearlas. Conectores: J101/J102 (pads de breakout "
                     "con los nombres de UG536), EXP header P100, Mini Simplicity P801, USB-C y Ethernet. "
                     "Programar el nodo: VDD->VRF, GND, DIO->F0, CLK->F1, NRST->F4; VCOM: PA08->F6, "
                     "PA09->F7, PA00->F8, PA10->F9 y puente VMCU->F5.")
    props = root.find("properties")
    if props is not None:
        for p in props:
            if p.get("name") == "kit":
                p.text = "FG25-PK6011A (BRD4002A + BRD4270B montada)"
    views = root.find("views")
    for v in views:
        for li in v.iter("layers"):
            img = li.get("image", "")
            for k, fn in files_for("wilink_brd4002a").items():
                kind = {"bb": "breadboard", "sch": "schematic", "pcb": "pcb", "icon": "icon"}[k]
                if img.endswith(fn):
                    li.set("image", f"{kind}/{files[k]}")
    f = '<?xml version="1.0" encoding="UTF-8"?>\n' + ET.tostring(root, encoding="unicode")
    return build_fzpz("FG25-PK6011A_kit_montado.fzpz", mid, f, {
        "breadboard": (files["bb"], bb), "schematic": (files["sch"], sch),
        "pcb": (files["pcb"], pcb), "icon": (files["icon"], icon)})


if __name__ == "__main__":
    for p in (mainboard(), radioboard(), nodo(), kit_montado(), rpi4()):
        n, errs = validar(p)
        print(f"{os.path.basename(p)}: {n} conectores, {'OK' if not errs else errs}")
