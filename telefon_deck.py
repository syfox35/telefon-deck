# -*- coding: utf-8 -*-
"""Telefon Deck: eski telefonunu Stream Deck gibi kullan.

Bu dosyaya çift tıkla, açılan pencerede yazan adresi telefonun tarayıcısına yaz.
CPU sıcaklığı için Libre Hardware Monitor açık olmalı (web sunucusu çalışır halde).
"""
import base64
import ctypes
import glob
import html
import http.client
import json
import os
import queue
import re
import shutil
import socket
import struct
import subprocess
import tempfile
import threading
import time
import sys
import unicodedata
import urllib.parse
import urllib.request
import uuid
import zipfile
import zlib
from ctypes import wintypes
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

# Otomatik güncelleme: İndirilenler klasörüne sürüm numarası daha büyük bir telefon_deck
# dosyası gelirse program onu kendi yerine kurup yeniden başlar.
SURUM = 202612310015  # her yeni sürümde bu sayıyı büyüt

# Yeni sürümler internetten buradan alınır (GitHub). Boş bırakılırsa bakılmaz.
GUNCELLEME_ADRESI = "https://raw.githubusercontent.com/syfox35/telefon-deck/main/telefon_deck.py"

PORT = 8765
LHM_PORT = 8085  # Libre Hardware Monitor web sunucusu

# Medal'da klip almak için ayarlı tuş (Medal > Settings > Clip Settings).
# Orada değiştirdiysen burayı da değiştir. Örnek: "F8" veya "ALT+F9"
MEDAL_TUSU = "F8"

# Discord'da mikrofon için atadığın tuş
# (Discord > Ayarlar > Keybinds > Toggle Mute). İkisi aynı olmalı.
DISCORD_MIKROFON_TUSU = "CTRL+SHIFT+F9"

# BUTONLAR: ("Butonda yazan", "Ne açılacak", "Renk", "Simge")
# Yeni buton için bir satırı kopyalayıp değiştir.
# Bir program açmak için yolunu şöyle yaz:  r"C:\Klasor\program.exe"
# Simgeler: nisangah, kilic, oyun, kulaklik, cip, oynat, uygulama
BUTONLAR = [
    ("CS2",            "steam://rungameid/730",           "#eda63a", "nisangah"),
    ("LoL",            "LOL",                             "#2fd0c0", "kilic"),
    ("Steam",          "steam://open/main",               "#4aa8e8", "oyun"),
    ("Discord",        "discord://",                      "#8089ff", "kulaklik"),
    ("Donanım Arşivi", "DONANIMARSIVI",                   "#b47cf7", "cip"),
    ("YouTube",        "https://www.youtube.com",         "#ff5252", "oynat"),
]

# Alttaki küçük tuş sırası
EYLEMLER = [
    ("Mikrofon", "MIKROFON", "#46d68a", "mikrofon"),
    ("Ses",      "SESSIZ",   "#c5ccd8", "ses"),
    ("Ekran foto",   "EKRAN", "#4aa8e8", "kamera"),
    ("Klip (Medal)", "KLIP",  "#ff9f43", "klip"),
    ("Galeri",       "GALERI", "#c99bff", "galeri"),
]

# Müzik tuşları
MEDYA = [
    ("Önceki şarkı",   "ONCEKI",  "#eef0f4", "onceki"),
    ("Durdur / oynat", "OYNAT",   "#eef0f4", "durdur"),
    ("Sonraki şarkı",  "SONRAKI", "#eef0f4", "sonraki"),
]

# Yapay zeka tuşları
YAPAYZEKA = [
    ("ChatGPT",     "UYGULAMA:chatgpt",    "#3fd0a0", "balon"),
    ("Claude",      "UYGULAMA:claude",     "#f0986c", "ampul"),
    ("Antigravity", "ANTIGRAVITY",         "#6fa8ff", "roket"),
]

# Diğer tuşlar (ızgarada en sona eklenir)
EKSTRA = [
    ("Diğer ekrana", "DIGER_EKRAN", "#f472b6", "tasi"),
]

TUMU = BUTONLAR + EYLEMLER + MEDYA + YAPAYZEKA + EKSTRA

# Donanım Arşivi tuşu: Brave'in ilk sekmesine geçer. Orada site yoksa bu adresi açar.
DA_ADRESI = "https://forum.donanimarsivi.com"

# Açıldıktan sonra penceresi zorla öne getirilecek programlar
ONE_ALINACAK = {"discord://": "discord.exe"}

SAYFA = """<!doctype html>
<html lang="tr">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, maximum-scale=1, viewport-fit=cover">
<meta name="apple-mobile-web-app-capable" content="yes">
<meta name="mobile-web-app-capable" content="yes">
<meta name="apple-mobile-web-app-status-bar-style" content="black">
<meta name="theme-color" content="#14161b">
<title>Telefon Deck</title>
<style>
  * { box-sizing: border-box; margin: 0; padding: 0; -webkit-tap-highlight-color: transparent;
      -webkit-user-select: none; user-select: none; }
  html, body { height: 100%; overflow: hidden; background: #14161b; }
  body { color: #eef0f4; touch-action: manipulation;
         font-family: "Roboto Condensed", sans-serif-condensed, "Arial Narrow", system-ui, sans-serif; }
  button { font: inherit; color: inherit; border: 0; cursor: pointer; }
  button:focus-visible, input:focus-visible { outline: 3px solid #fff; outline-offset: 2px; }
  [hidden] { display: none !important; }

  main { height: 100vh; height: 100dvh; display: grid; gap: 10px;
         padding: max(12px, env(safe-area-inset-top)) max(12px, env(safe-area-inset-right))
                  max(12px, env(safe-area-inset-bottom)) max(12px, env(safe-area-inset-left));
         grid-template-columns: minmax(0, 1fr); grid-template-rows: auto minmax(0, 1fr) auto;
         grid-template-areas: "ust" "sol" "sag"; }
  #sol { grid-area: sol; min-height: 0; display: flex; flex-direction: column; gap: 9px; }
  #sag { grid-area: sag; display: flex; flex-direction: column; gap: 10px; }

  header { grid-area: ust; display: flex; justify-content: space-between; align-items: center; gap: 6px; }
  header button { white-space: nowrap; border-radius: 999px; padding: 7px 12px; font-size: 14px; }
  .zaman { flex: none; line-height: 1; }
  #saat { display: block; font-size: 28px; font-weight: 700; font-variant-numeric: tabular-nums; }
  #tarih { display: block; font-size: 11px; color: #9aa1b1; margin-top: 2px; white-space: nowrap; }
  #baglanti { font-size: 13px; color: #9aa1b1; white-space: nowrap; }
  #baglanti::before { content: ""; display: inline-block; width: 8px; height: 8px; margin-right: 5px;
      border-radius: 50%; background: #46d68a; }
  body.kopuk #baglanti::before { background: #ff5a4f; }
  #tam { background: #252933; }
  #macdugme { background: #3a2c14; color: #ffb02e; }

  /* tuşlar: boş bölme yok, son satır kalan yeri kendisi doldurur */
  #tuslar { display: flex; flex-wrap: wrap; gap: 9px; min-height: 0; flex: 2 1 0; }
  #tuslar .tus { flex: 1 1 calc(25% - 7px); }
  #eylemler { display: flex; gap: 9px; min-height: 0; flex: 1 1 0; }
  #eylemler .tus { flex: 1 1 0; }
  #tuslar:empty, #eylemler:empty { display: none; }
  .tus { display: flex; flex-direction: column; align-items: center; justify-content: center;
         gap: 5px; min-height: 0; min-width: 0; overflow: hidden; padding: 4px 2px; border-radius: 15px;
         font-size: 13px; font-weight: 700; line-height: 1.1; text-align: center;
         background: radial-gradient(120% 85% at 50% 115%, var(--isik), transparent 70%), #20232b;
         box-shadow: inset 0 1px 0 rgba(255,255,255,.1), 0 3px 0 #08090c;
         transition: transform .08s, box-shadow .08s; }
  .tus:active, .tus.basildi { transform: translateY(2px);
         box-shadow: inset 0 0 0 2px var(--renk), 0 1px 0 #08090c; }
  .tus svg { width: 28px; height: 28px; min-height: 0; flex: 0 1 auto; fill: none; stroke: var(--renk);
             stroke-width: 1.8; stroke-linecap: round; stroke-linejoin: round;
             filter: drop-shadow(0 0 6px var(--isik)); }
  .tus { position: relative; isolation: isolate; text-shadow: 0 1px 3px #000, 0 0 8px #000a; }
  .tus .logo, .tus .arka { display: none; pointer-events: none; }
  .tus.logolu .logo { display: block; width: 36px; height: 36px; min-height: 0; flex: 0 1 auto;
      object-fit: contain; filter: drop-shadow(0 2px 5px #000b); }
  .tus.logolu svg { display: none; }
  .tus.resimli .arka { display: block; position: absolute; inset: 0; width: 100%; height: 100%;
      object-fit: cover; z-index: -2; }
  .tus.resimli::after { content: ""; position: absolute; inset: 0; z-index: -1;
      background: linear-gradient(#0003 20%, #000c); }

  /* her tuşun kendi teması */
  .tus.t-cs2 { background: repeating-linear-gradient(-45deg, #ffb02e3d 0 5px, transparent 5px 12px)
      bottom / 100% 28% no-repeat, radial-gradient(90% 70% at 50% 30%, #75521a, transparent), #1d190f; }
  .tus.t-lol { background: repeating-linear-gradient(45deg, #d9b45a2e 0 1px, transparent 1px 11px),
      repeating-linear-gradient(-45deg, #d9b45a2e 0 1px, transparent 1px 11px),
      radial-gradient(90% 75% at 50% 35%, #0f6b73, #081a2c); }
  .tus.t-steam { background: radial-gradient(circle at 100% 0, transparent 30%, #66c0f455 31% 34%,
      transparent 35% 50%, #66c0f433 51% 54%, transparent 55%), linear-gradient(160deg, #235383, #0f1927); }
  .tus.t-discord { background: radial-gradient(circle at 10% 15%, #9aa2ff77 0 20%, transparent 21%),
      radial-gradient(circle at 95% 85%, #5865f2 0 34%, transparent 35%), #30357a; }
  .tus.t-donanimarsivi { background: linear-gradient(#c79bff2e 1px, transparent 1px) 0 0 / 13px 13px,
      linear-gradient(90deg, #c79bff2e 1px, transparent 1px) 0 0 / 13px 13px,
      radial-gradient(90% 75% at 50% 35%, #55308a, #1c1330); }
  .tus.t-youtube { background: repeating-linear-gradient(0deg, #ffffff12 0 1px, transparent 1px 5px),
      radial-gradient(90% 75% at 50% 35%, #ad1a22, #2a0a0c); }
  .tus.t-chatgpt { background: radial-gradient(#5fe8b866 1px, transparent 2px) 0 0 / 11px 11px,
      linear-gradient(165deg, #146552, #0c211e); }
  .tus.t-claude { background: repeating-conic-gradient(at 50% 38%, #ffb08a26 0 8deg, transparent 8deg 24deg),
      radial-gradient(90% 75% at 50% 38%, #8a4628, #2a1a14); }
  .tus.t-antigravity { background: radial-gradient(circle at 18% 22%, #fff 0 1px, transparent 2px),
      radial-gradient(circle at 80% 14%, #fff 0 1px, transparent 2px),
      radial-gradient(circle at 68% 46%, #ffffffaa 0 1px, transparent 2px),
      radial-gradient(circle at 24% 64%, #ffffffaa 0 1px, transparent 2px),
      radial-gradient(circle at 88% 72%, #fff 0 1px, transparent 2px),
      radial-gradient(120% 55% at 50% 112%, #6fa8ffcc, transparent 72%), linear-gradient(#080c26, #1d2456); }
  .tus.t-digerekrana { background: linear-gradient(115deg, #8a2a63 0 50%, #3a1433 50%); }
  .tus.t-mikrofon { background: repeating-radial-gradient(circle at 50% 36%, #46d68a2b 0 2px,
      transparent 2px 12px), #12321f; }
  .tus.t-ses { background: repeating-linear-gradient(90deg, #c5ccd833 0 5px, transparent 5px 10px)
      bottom / 100% 26% no-repeat, linear-gradient(165deg, #3a4150, #20242e); }
  .tus.t-ekranfoto { background: radial-gradient(circle at 50% 36%, transparent 23px, #4aa8e855 24px 26px,
      transparent 27px 31px, #4aa8e82b 32px 33px, transparent 34px), #12283d; }
  .tus.t-galeri { background: linear-gradient(135deg, transparent 58%, #c99bff30 59% 74%, transparent 75%),
      linear-gradient(160deg, #46306b, #1c1530); }
  .tus.t-klip { background: radial-gradient(circle at 85% 14%, #ff5a4f 0 4px, #ff5a4f55 5px 7px,
      transparent 8px), linear-gradient(160deg, #73400f, #24170d); }

  .tus .carpi { display: none; }
  .tus.kapali { --renk: #ff5a4f !important; --isik: #ff5a4f88 !important; color: #ff8a82; background: #571b18; }
  .tus.kapali .carpi { display: inline; }
  .tus.kapali .dalga { display: none; }

  /* Spotify kartı: arka plan albüm kapağının renklerini alır */
  #calan { position: relative; isolation: isolate; overflow: hidden; min-width: 0; min-height: 0;
           display: flex; flex-direction: column; justify-content: space-evenly; gap: 4px; padding: 8px 12px;
           border-radius: 20px; background: linear-gradient(150deg, #1d3a2c, #1b1e25 65%);
           box-shadow: inset 0 0 0 1px rgba(255,255,255,.08); }
  #calan::before { content: ""; position: absolute; inset: -30px; z-index: -1;
           background: var(--resim, none) center / cover; filter: blur(22px) brightness(.5) saturate(1.6); }
  .parca { display: flex; align-items: center; gap: 12px; min-width: 0; }
  #kapakkutu { flex: none; position: relative; width: min(66px, 18vh); aspect-ratio: 1;
           display: grid; place-items: center; overflow: hidden; border-radius: 14px; background: #ffffff14;
           box-shadow: 0 6px 16px #0007; }
  #kapakkutu svg { width: 42%; height: 42%; fill: #8a92a3; }
  #kapak { position: absolute; inset: 0; width: 100%; height: 100%; object-fit: cover; }
  .yazi { flex: 1; min-width: 0; }
  #sarki, #sanatci { overflow: hidden; text-overflow: ellipsis; line-height: 1.2; }
  #sarki { font-size: 18px; font-weight: 700; display: -webkit-box; -webkit-box-orient: vertical;
           -webkit-line-clamp: 2; }
  #sanatci { font-size: 14px; color: #d3d8e2; min-height: 1.2em; margin-top: 3px; white-space: nowrap; }
  #calan.durdu #sarki, #calan.durdu #sanatci { color: #a7aebd; }
  #ilerleme { display: flex; align-items: center; gap: 7px; font-size: 11px; line-height: 1;
      font-variant-numeric: tabular-nums; color: #d3d8e2; }
  .cizgi { flex: 1; height: 4px; border-radius: 2px; overflow: hidden; background: #ffffff33; }
  .cizgi i { display: block; height: 100%; width: 0; background: #fff; }
  .parca { cursor: pointer; }
  #medya { display: flex; justify-content: center; align-items: center; gap: 30px; }
  #medya .tus { flex: none; width: 34px; height: 34px; padding: 0; border-radius: 50%;
           background: rgba(255,255,255,.14); box-shadow: none; }
  #medya .tus:nth-child(2) { width: 42px; height: 42px; background: #fff; color: #14161b; }
  #medya .tus:active, #medya .tus.basildi { transform: scale(.9); box-shadow: none; }
  #medya .tus svg { width: 52%; height: 52%; fill: currentColor; stroke: none; filter: none; }
  #calan.durdu #medya .dur, #calan:not(.durdu) #medya .cal { display: none; }

  /* CS2 maç ekranı: oyunun kendi göstergesi gibi, arkada Steam'in oyun görseli */
  #hud { position: fixed; inset: 0; z-index: 4; isolation: isolate; overflow: hidden; display: flex; flex-direction: column;
         padding: max(8px, env(safe-area-inset-top)) max(14px, env(safe-area-inset-right))
                  max(8px, env(safe-area-inset-bottom)) max(14px, env(safe-area-inset-left));
         gap: 4px; color: #ece7d3; font-weight: 700; font-variant-numeric: tabular-nums; white-space: nowrap;
         text-shadow: 0 1px 3px #000d, 0 0 10px #000a;
         background: linear-gradient(#05070ab8, #05070a26 34%, #05070a26 56%, #05070ae6),
         var(--cs2resim, none) center / cover, linear-gradient(135deg, #5a4420, #1b222d 55%, #10141b); }
  #hudflas, #hudetki { position: absolute; inset: 0; pointer-events: none; }
  #hudflas { z-index: 2; background: #fff; opacity: 0; transition: opacity .3s; }
  #hudetki { z-index: -1; transition: box-shadow .3s, background .3s; }
  #hud.yaniyor #hudetki { box-shadow: inset 0 0 70px 24px #ff7a18cc; }
  #hud.kurulu #hudetki { box-shadow: inset 0 0 60px 12px #e0251cd0; animation: yanson .5s ease-in-out infinite alternate; }
  @keyframes yanson { from { opacity: 1; } to { opacity: .3; } }
  .ct { --takim: #8cc4f4; }
  .te { --takim: #f2bd4c; }

  .hudust { display: grid; grid-template-columns: 1fr auto 1fr; align-items: start; gap: 8px; }
  .hudsol img { display: block; max-width: min(100%, 27vw); max-height: min(13vh, 48px);
         filter: drop-shadow(0 1px 4px #000c); }
  .hudsol b { font-size: min(5.5vh, 3vw, 20px); font-style: italic; }
  .hudskor { display: flex; align-items: stretch; gap: 3px; text-align: center; }
  .takimpuan { min-width: min(13vw, 66px); padding: 1px 6px 3px; background: #0b0e13cc; border-top: 3px solid var(--takim); }
  .takimpuan b { display: block; font-size: min(10vh, 7vw, 36px); line-height: 1.05; color: var(--takim); }
  .takimpuan span { display: block; font-size: 11px; color: var(--takim); }
  .harp { display: flex; flex-direction: column; justify-content: center; min-width: min(17vw, 92px);
         padding: 0 6px; background: #0b0e13cc; font-size: 15px; }
  .harp span + span { font-size: 12px; color: #b9b6a8; }
  .hudsag { display: flex; flex-direction: column; align-items: flex-end; gap: 4px; }
  #para { font-size: min(8.500vh, 5.500vw, 30px); line-height: 1; color: #9be36f; }
  #hudtus { padding: 4px 12px; font-size: 13px; background: #0b0e13cc; border-radius: 3px; }
  #gecmis { display: flex; justify-content: center; gap: 3px; min-height: 6px; }
  #gecmis i { flex: 0 1 12px; height: 6px; transform: skewX(-25deg); background: var(--takim); }

  .hudorta { position: relative; flex: 1; min-height: 0; display: flex; flex-direction: column;
         align-items: center; justify-content: center; gap: 6px; }
  #nisan { position: relative; flex: none; width: 34px; height: 34px; filter: drop-shadow(0 0 2px #000);
         background: linear-gradient(#5dff6e, #5dff6e) 0 50% / 11px 2px no-repeat,
                     linear-gradient(#5dff6e, #5dff6e) 100% 50% / 11px 2px no-repeat,
                     linear-gradient(#5dff6e, #5dff6e) 50% 0 / 2px 11px no-repeat,
                     linear-gradient(#5dff6e, #5dff6e) 50% 100% / 2px 11px no-repeat; }
  #olay { padding: 4px 22px; font-size: min(7.500vh, 5.500vw, 24px); background: #0b0e13d9;
         border-left: 4px solid var(--olayrenk, #ece7d3); border-right: 4px solid var(--olayrenk, #ece7d3); }
  .hudorta.olayli #nisan { display: none; }
  #lesler { display: flex; align-items: center; gap: 5px; min-height: 24px; }
  #lesler svg { width: 24px; height: 24px; fill: #ece7d3; filter: drop-shadow(0 1px 3px #000); }
  #lesler svg.kafadan { fill: #ffc93c; }

  .hudalt { display: flex; justify-content: space-between; align-items: flex-end; gap: 10px; }
  .kda { display: flex; gap: 12px; font-size: 12px; color: #c9c5b4; }
  .kda b { font-size: 17px; color: #fff; }
  .cansatir { display: flex; align-items: center; gap: 7px; }
  .cansatir svg { width: min(6vh, 22px); height: min(6vh, 22px); fill: currentColor; filter: drop-shadow(0 1px 3px #000); }
  .cansatir b { min-width: 2.100em; font-size: min(13vh, 9vw, 48px); line-height: 1; font-style: italic; }
  #hud.azcan #cankutu { color: #ff5146; }
  #cankutu { display: flex; align-items: center; gap: 7px; }
  #cancubuk { height: 4px; background: #ffffff30; }
  #cancubuk i { display: block; height: 100%; background: currentColor; transition: width .3s; }
  .hudcan { min-width: 0; }
  .hudsilah { display: flex; flex-direction: column; align-items: flex-end; min-width: 0; }
  #ceptekiler { display: flex; flex-wrap: wrap; justify-content: flex-end; gap: 4px; font-size: 12px; white-space: nowrap; }
  #ceptekiler span { padding: 1px 7px; background: #0b0e13cc; border-bottom: 2px solid #ece7d3; }
  #ceptekiler span.onemli { border-color: #f2bd4c; color: #f2bd4c; }
  #silah { font-size: min(5.500vh, 19px); }
  .mermi b { font-size: min(13vh, 9vw, 48px); line-height: 1; font-style: italic; }
  .mermi span { font-size: min(7vh, 24px); color: #b9b6a8; margin-left: 4px; }
  .mermi.az b { color: #ff5146; }

  #hudtuslar { height: min(15vh, 58px); flex: none; white-space: normal; text-shadow: none; }
  #hudtuslar #eylemler { height: 100%; gap: 6px; }
  #hudtuslar .tus { min-height: 0; padding: 2px; gap: 1px; border-radius: 4px; font-size: 11px; }
  #hudtuslar .tus svg, #hudtuslar .tus .logo { width: 20px; height: 20px; }
  @media (orientation: portrait) {
    .hudust { grid-template-columns: 1fr 1fr; }
    .hudskor { grid-column: 1 / -1; grid-row: 2; justify-content: center; }
    .hudsol img { max-width: 44vw; }
    .hudalt { flex-direction: column; align-items: stretch; }
    #hudtuslar { height: 66px; }
  }

  #sesbolumu { position: relative; --y: 46px; --dolgu: #c4740f; }
  #sesbolumu > svg, #sesyazi { position: absolute; top: 50%; transform: translateY(-50%);
      pointer-events: none; filter: drop-shadow(0 1px 2px #000b); }
  #sesbolumu > svg { left: 13px; width: 22px; height: 22px; fill: none; stroke: #fff; stroke-width: 2;
      stroke-linecap: round; stroke-linejoin: round; }
  #sesyazi { right: 14px; font-size: 19px; font-variant-numeric: tabular-nums; }
  #sesbolumu .carpi { display: none; }
  #sesbolumu.sessiz { --dolgu: #555b69; }
  #sesbolumu.sessiz .carpi { display: inline; }
  #sesbolumu.sessiz .dalga { display: none; }
  input[type=range] { -webkit-appearance: none; appearance: none; display: block; width: 100%;
      height: var(--y); overflow: hidden; border-radius: 15px; --dolu: 0%;
      background: linear-gradient(90deg, var(--dolgu) var(--dolu), #252932 var(--dolu)); }
  input[type=range]::-webkit-slider-runnable-track { height: var(--y); background: transparent; }
  input[type=range]::-webkit-slider-thumb { -webkit-appearance: none; width: 5px; height: 24px;
      margin-top: calc((var(--y) - 24px) / 2); border-radius: 3px; background: #fff; }
  input[type=range]::-moz-range-thumb { width: 5px; height: 24px; border: 0; border-radius: 3px;
      background: #fff; }

  /* CPU / GPU: ısı göstergesi halka, yanında yük */
  #olcum { display: grid; grid-template-columns: 1fr 1fr; gap: 10px; }
  .olcum { display: flex; align-items: center; gap: 9px; min-width: 0; padding: 8px 10px;
      border-radius: 18px; background: #1b1e25; }
  .halka { --oran: 0%; --renk: #2f333e; position: relative; isolation: isolate; flex: none;
      width: 54px; height: 54px; display: grid; place-items: center; }
  .halka::before { content: ""; position: absolute; inset: 0; z-index: -1; border-radius: 50%;
      background: conic-gradient(from 225deg, var(--renk) var(--oran), #30343f var(--oran) 75%, transparent 75%);
      -webkit-mask: radial-gradient(closest-side, transparent 76%, #000 79%);
              mask: radial-gradient(closest-side, transparent 76%, #000 79%); }
  .halka .isi { font-size: 19px; font-variant-numeric: tabular-nums; }
  .olcum .ad { font-size: 15px; font-weight: 700; }
  .olcum .yuk { font-size: 13px; color: #9aa1b1; white-space: nowrap; }
  #tarih.uyari { color: #ffb02e; }

  #bildirim { position: fixed; left: 50%; top: 58px; transform: translateX(-50%);
              width: max-content; max-width: 90%; background: #eef0f4; color: #14161b;
              padding: 8px 16px; border-radius: 12px; font-weight: 700; text-align: center;
              opacity: 0; pointer-events: none; transition: opacity .15s; z-index: 5; }
  #bildirim.gorun { opacity: 1; }

  /* galeri: ekran görüntüleri */
  #galeri, #buyuk { position: fixed; inset: 0; z-index: 6; display: flex; flex-direction: column; gap: 10px;
      background: #14161b; padding: max(12px, env(safe-area-inset-top)) max(12px, env(safe-area-inset-right))
      max(12px, env(safe-area-inset-bottom)) max(12px, env(safe-area-inset-left)); }
  .galust, .buyukalt { flex: none; display: flex; justify-content: space-between; align-items: center; gap: 8px; }
  .galust b { font-size: 19px; }
  #galeri button.dugme, .buyukalt .dugme, #duzenpanel .dugme { background: #252933; border-radius: 999px; padding: 9px 16px;
      font-size: 14px; color: #eef0f4; text-decoration: none; white-space: nowrap; }
  #galliste { flex: 1; min-height: 0; overflow-y: auto; display: grid; gap: 10px; align-content: start;
      grid-template-columns: repeat(auto-fill, minmax(150px, 1fr)); }
  #galliste button { background: #1b1e25; border-radius: 12px; overflow: hidden; font-size: 12px; color: #c9cfdb; }
  #galliste img { display: block; width: 100%; aspect-ratio: 16 / 9; object-fit: cover; background: #252933; }
  #galliste span { display: block; padding: 5px; }
  #galbos { color: #9aa1b1; text-align: center; margin: auto; }
  #buyuk { z-index: 7; background: #000; }
  #buyukresim { flex: 1; min-height: 0; width: 100%; object-fit: contain; }
  #sonfoto { position: fixed; right: 12px; bottom: 12px; z-index: 5; width: 190px; padding: 3px;
      border-radius: 12px; background: #eef0f4; box-shadow: 0 8px 24px #000b; }
  #sonfoto img { display: block; width: 100%; border-radius: 9px; }

  /* tuş düzenleme: sağ tarafın yerine bu panel gelir */
  body.duzen #sag > :not(#duzenpanel) { display: none !important; }
  #duzenpanel { flex: 1 1 auto; min-height: 0; display: flex; flex-direction: column; gap: 7px; padding: 10px 12px;
      border-radius: 18px; background: #1b1e25; font-size: 13px; color: #c9cfdb; }
  #duzenpanel b { font-size: 17px; color: #eef0f4; }
  .duzendugme { display: flex; gap: 6px; }
  #duzenpanel .dugme { flex: 1; padding: 8px 6px; }
  #duzenpanel .dugme.ana { background: #eef0f4; color: #14161b; font-weight: 700; }
  #duzenpanel .dugme:disabled { opacity: .4; }
  #gizliler { flex: 1 1 auto; min-height: 0; overflow-y: auto; display: flex; flex-wrap: wrap;
      align-content: flex-start; gap: 6px; }
  #gizliler .tus { width: 62px; height: 54px; font-size: 10px; gap: 2px; border-radius: 11px; }
  #gizliler .tus svg, #gizliler .tus .logo { width: 20px; height: 20px; }
  body.duzen #tuslar .tus, body.duzen #eylemler .tus { outline: 2px dashed #ffffffaa; outline-offset: -4px; }
  body.duzen #tuslar .tus.secili, body.duzen #eylemler .tus.secili { outline: 4px solid #fff;
      transform: scale(.93); }

  #perde { position: fixed; inset: 0; z-index: 9; width: 100%; background: #14161bf2; font-size: 22px;
      font-weight: 700; }

  /* detaylı müzik ekranı */
  #muzik { position: fixed; inset: 0; z-index: 6; isolation: isolate; overflow: hidden; display: flex;
      flex-direction: column; gap: 8px; background: #14161b; padding: max(10px, env(safe-area-inset-top))
      max(16px, env(safe-area-inset-right)) max(10px, env(safe-area-inset-bottom)) max(16px, env(safe-area-inset-left)); }
  #muzik::before { content: ""; position: absolute; inset: -40px; z-index: -1;
      background: var(--resim, none) center / cover; filter: blur(36px) brightness(.38) saturate(1.5); }
  #muzik .dugme { background: #ffffff1f; border-radius: 999px; padding: 7px 16px; font-size: 14px; }
  .muzikgovde { flex: 1; min-height: 0; display: flex; align-items: center; justify-content: center; gap: 22px; }
  #mkapak { flex: none; position: relative; width: min(38vw, 72vh); aspect-ratio: 1; display: grid;
      place-items: center; overflow: hidden; border-radius: 20px; background: #ffffff14; box-shadow: 0 12px 34px #0009; }
  #mkapak svg { width: 38%; height: 38%; fill: #8a92a3; }
  #mresim { position: absolute; inset: 0; width: 100%; height: 100%; object-fit: cover; }
  .muzikbilgi { flex: 1; min-width: 0; max-width: 520px; display: flex; flex-direction: column; gap: 5px; }
  #msarki, #msanatci, #malbum { overflow: hidden; line-height: 1.2; }
  #msarki { font-size: 25px; font-weight: 700; display: -webkit-box; -webkit-box-orient: vertical;
      -webkit-line-clamp: 2; }
  #msanatci, #malbum { white-space: nowrap; text-overflow: ellipsis; }
  #msanatci { font-size: 17px; color: #e3e6ee; }
  #malbum { font-size: 14px; color: #aab1c0; min-height: 1.2em; }
  #sar { --y: 28px; --dolgu: #46d68a; border-radius: 9px; margin-top: 4px; }
  #sar::-webkit-slider-thumb { margin-top: 2px; }
  .sureler { display: flex; justify-content: space-between; font-size: 13px; margin-top: 3px;
      font-variant-numeric: tabular-nums; color: #d3d8e2; }
  .mtuslar { display: flex; justify-content: space-between; align-items: center; margin-top: 4px; }
  .mtuslar button { position: relative; flex: none; width: 46px; height: 46px; border-radius: 50%;
      background: #ffffff1c; display: grid; place-items: center; }
  .mtuslar svg { width: 24px; height: 24px; fill: none; stroke: currentColor; stroke-width: 1.8;
      stroke-linecap: round; stroke-linejoin: round; }
  .mtuslar svg.dolu { fill: currentColor; stroke: none; }
  .mtuslar #moynat { width: 60px; height: 60px; background: #fff; color: #14161b; }
  #muzik.durdu .dur, #muzik:not(.durdu) .cal { display: none; }
  .mtuslar button.acik { color: #46d68a; background: #46d68a2b; }
  .mtuslar button:disabled { opacity: .3; }
  #bir { position: absolute; right: 8px; top: 6px; font: 700 11px sans-serif; display: none; }
  #tekrar.tek #bir { display: block; }
  @media (orientation: portrait) {
    .muzikgovde { flex-direction: column; justify-content: space-evenly; gap: 12px; }
    #mkapak { width: min(78vw, 40vh); }
    .muzikbilgi { flex: none; width: 100%; }
  }

  @media (orientation: landscape) {
    main { grid-template-columns: minmax(0, 1fr) minmax(268px, 40%);
           grid-template-rows: auto minmax(0, 1fr);
           grid-template-areas: "sol ust" "sol sag"; }
    #sag { min-height: 0; gap: 8px; }
    #calan { flex: 1 1 0; }
    #tuslar .tus { flex-basis: calc(20% - 8px); }
    .tus { font-size: min(13px, 1.7vw); padding: 4px 0; }
  }
  @media (orientation: portrait) {
    #tuslar { flex: 3 1 0; }
  }
  @media (orientation: portrait) and (max-height: 690px) {
    .tus { gap: 2px; font-size: 12px; }
    .tus svg, .tus.logolu .logo { width: 24px; height: 24px; }
    .tus.logolu svg { display: none; }
    #kapakkutu { width: min(70px, 12vh); }
    .olcum .yuk { display: none; }
  }
  @media (max-height: 660px) {
  }
  @media (orientation: landscape) and (max-height: 330px) {
    #saat { font-size: 22px; }
    #tarih { font-size: 10px; margin-top: 1px; }
    header button { padding: 5px 9px; font-size: 13px; }
    .tus { gap: 2px; }
    .tus svg, .tus.logolu .logo { width: 24px; height: 24px; }
    .tus.logolu svg { display: none; }
    #calan { padding: 6px 9px; gap: 3px; }
    #kapakkutu { width: min(50px, 17vh); border-radius: 10px; }
    #sarki { font-size: 15px; }
    #sanatci { font-size: 12px; margin-top: 1px; }
    #medya { gap: 22px; }
    #medya .tus { width: 30px; height: 30px; }
    #medya .tus:nth-child(2) { width: 36px; height: 36px; }
    #sesbolumu { --y: 36px; }
    .olcum { padding: 4px 8px; gap: 7px; }
    .halka { width: 40px; height: 40px; }
    .halka .isi { font-size: 15px; }
    .olcum .ad { font-size: 13px; }
    .olcum .yuk { font-size: 11px; }
    #sag { gap: 5px; }
  }
  @media (prefers-reduced-motion: reduce) { * { transition: none !important; animation: none !important; } }
</style>
</head>
<body>
<main>
  <header><div class="zaman"><span id="saat"></span><span id="tarih"></span></div><span id="baglanti"></span><button id="macdugme" hidden>Tuşlar</button><button id="tam">Tam ekran</button></header>
  <div id="sol">
    <div id="tuslar">__BUTONLAR__</div>
    <div id="eylemler">__EYLEMLER__</div>
  </div>
  <div id="sag">
  <div id="calan" class="durdu">
    <div class="parca">
      <div id="kapakkutu">
        <svg viewBox="0 0 24 24" aria-hidden="true"><path d="M9 3l11-2v15.5a3.5 3.5 0 1 1-2-3.16V6.4L11 7.7v11.8a3.5 3.5 0 1 1-2-3.16z"/></svg>
        <img id="kapak" alt="" hidden>
      </div>
      <div class="yazi">
        <div id="sarki">Şu an bir şey çalmıyor</div>
        <div id="sanatci"></div>
      </div>
    </div>
    <div id="ilerleme" hidden><span id="gecen">0:00</span><div class="cizgi"><i id="dolan"></i></div><span id="toplam">0:00</span></div>
    <div id="medya">__MEDYA__</div>
  </div>
  <div id="sesbolumu">
    <input id="ses" type="range" min="0" max="100" value="0" aria-label="Ses düzeyi">
    <svg viewBox="0 0 24 24" aria-hidden="true"><path d="M4 9h4l5-4v14l-5-4H4z"/><path class="dalga" d="M16.500 8.500a5 5 0 0 1 0 7M19 6a8.500 8.500 0 0 1 0 12"/><path class="carpi" d="M17 9.500l5 5M22 9.500l-5 5"/></svg>
    <b id="sesyazi">–</b>
  </div>
  <div id="olcum">
    <div class="olcum" id="cpu"><div class="halka"><b class="isi">–</b></div>
      <div><div class="ad">CPU</div><div class="yuk">Yük –</div></div></div>
    <div class="olcum" id="gpu"><div class="halka"><b class="isi">–</b></div>
      <div><div class="ad">GPU</div><div class="yuk">Yük –</div></div></div>
  </div>
  <div id="duzenpanel" hidden>
    <b>Tuşları düzenle</b>
    <span>Yer değiştirmek için iki tuşa sırayla dokun.</span>
    <div class="duzendugme">
      <button class="dugme" id="gizle" disabled>Gizle</button>
      <button class="dugme" id="sifirla">Sıfırla</button>
      <button class="dugme ana" id="bitti">Bitti</button>
    </div>
    <span id="gizlibaslik">Gizlenenler (geri almak için dokun)</span>
    <div id="gizliler">__GIZLILER__</div>
  </div>
  </div>
</main>
<div id="hud" hidden>
  <div id="hudetki"></div>
  <div id="hudflas"></div>
  <div class="hudust">
    <div class="hudsol"><img id="cslogo" alt="Counter-Strike 2" hidden><b id="csad">Counter-Strike 2</b></div>
    <div class="hudskor">
      <div class="takimpuan ct" id="bizkutu"><b id="biz">0</b><span id="bizad">Biz</span></div>
      <div class="harp"><span id="harita"></span><span id="tur"></span></div>
      <div class="takimpuan te" id="rakipkutu"><b id="rakip">0</b><span id="rakipad">Rakip</span></div>
    </div>
    <div class="hudsag"><b id="para"></b><button id="hudtus">Tuşlar</button></div>
  </div>
  <div id="gecmis"></div>
  <div class="hudorta">
    <div id="nisan"></div>
    <div id="olay" role="status" hidden></div>
    <div id="lesler"></div>
  </div>
  <div class="hudalt">
    <div class="hudcan">
      <div class="kda"><span><b id="oldurme">0</b> öldürme</span><span><b id="asist">0</b> asist</span><span><b id="olum">0</b> ölüm</span></div>
      <div id="cankutu">
        <div class="cansatir"><svg viewBox="0 0 24 24" aria-label="Can"><path d="M9 3h6v6h6v6h-6v6H9v-6H3V9h6z"/></svg><b id="can">–</b></div>
        <div class="cansatir"><svg viewBox="0 0 24 24" aria-label="Zırh"><path d="M12 2l8 3v6c0 5.500-3.500 9.500-8 11-4.500-1.500-8-5.500-8-11V5z"/></svg><b id="zirh">–</b></div>
      </div>
      <div id="cancubuk"><i></i></div>
    </div>
    <div class="hudsilah">
      <div id="ceptekiler"></div>
      <div id="silah"></div>
      <div class="mermi"><b id="sarjor"></b><span id="yedek"></span></div>
    </div>
  </div>
  <div id="hudtuslar"></div>
</div>
<div id="galeri" hidden>
  <div class="galust"><b>Ekran görüntüleri</b><button class="dugme" id="galkapat">Kapat</button></div>
  <div id="galliste"></div>
  <p id="galbos" hidden>Henüz ekran görüntüsü yok. Ekran foto tuşuna basınca burada görünür.</p>
</div>
<div id="buyuk" hidden>
  <img id="buyukresim" alt="Ekran görüntüsü">
  <div class="buyukalt">
    <button class="dugme" id="yenisi">Daha yeni</button><button class="dugme" id="eskisi">Daha eski</button>
    <a class="dugme" id="indir" download>Telefona indir</a><button class="dugme" id="buyukkapat">Kapat</button>
  </div>
</div>
<button id="sonfoto" hidden><img alt="Son ekran görüntüsü, büyütmek için dokun"></button>
<div id="muzik" hidden>
  <div class="galust"><b id="mkaynak">Şu an çalıyor</b><button class="dugme" id="muzikkapat">Kapat</button></div>
  <div class="muzikgovde">
    <div id="mkapak">
      <svg viewBox="0 0 24 24" aria-hidden="true"><path d="M9 3l11-2v15.5a3.5 3.5 0 1 1-2-3.16V6.4L11 7.7v11.8a3.5 3.5 0 1 1-2-3.16z"/></svg>
      <img id="mresim" alt="" hidden>
    </div>
    <div class="muzikbilgi">
      <div id="msarki"></div>
      <div id="msanatci"></div>
      <div id="malbum"></div>
      <div id="msarma">
        <input id="sar" type="range" min="0" max="100" value="0" aria-label="Şarkıda ileri geri sar">
        <div class="sureler"><span id="mgecen">0:00</span><span id="mtoplam">0:00</span></div>
      </div>
      <div class="mtuslar">
        <button id="karistir" aria-label="Karışık çal"><svg viewBox="0 0 24 24"><path d="M3 7h4l10 10h4M3 17h4l3-3M14 10l3-3h4M18 4l3 3-3 3M18 14l3 3-3 3"/></svg></button>
        <button data-m="ONCEKI" aria-label="Önceki"><svg viewBox="0 0 24 24" class="dolu"><path d="M6 5h2.4v14H6zM19 5v14L9 12z"/></svg></button>
        <button data-m="OYNAT" id="moynat" aria-label="Durdur ya da oynat"><svg viewBox="0 0 24 24" class="dolu"><path class="cal" d="M8 5v14l11-7z"/><path class="dur" d="M7 5h3.6v14H7zM13.4 5H17v14h-3.6z"/></svg></button>
        <button data-m="SONRAKI" aria-label="Sonraki"><svg viewBox="0 0 24 24" class="dolu"><path d="M15.6 5H18v14h-2.4zM5 5l10 7-10 7z"/></svg></button>
        <button id="tekrar" aria-label="Tekrar"><svg viewBox="0 0 24 24"><path d="M4 12V9a3 3 0 0 1 3-3h13M17 3l3 3-3 3M20 12v3a3 3 0 0 1-3 3H4M7 21l-3-3 3-3"/></svg><i id="bir">1</i></button>
      </div>
    </div>
  </div>
</div>
<div id="bildirim" role="status"></div>
<script>
const kaydirici = document.getElementById("ses");
const bildirim = document.getElementById("bildirim");
let sonDokunma = 0, bekleyen = null, gonderiliyor = false, sayac = 0, kopuk = false;

function bildir(metin, sure) {
  bildirim.textContent = metin;
  bildirim.classList.add("gorun");
  clearTimeout(sayac);
  if (sure !== 0) sayac = setTimeout(function () { bildirim.classList.remove("gorun"); }, sure || 1500);
}

const KOPUK = "Bilgisayara ulaşılamıyor. Siyah pencere açık mı?";

async function gonder(yol, sessizce) {
  try {
    const cevap = await fetch(yol, { method: "POST", headers: { "X-Deck": "1" } });
    const metin = await cevap.text();
    if (!sessizce || !cevap.ok) bildir(metin, cevap.ok ? 1500 : 5000);
    return cevap.ok;
  } catch (hata) {
    bildir(KOPUK, 4000);
  }
}

document.querySelectorAll(".tus").forEach(function (tus) {
  tus.addEventListener("click", function () {
    if (tus.dataset.ad) {  // müzik tuşları düzenlenmez
      if (uzunBasildi) { uzunBasildi = false; return; }
      if (duzen) { duzenDokun(tus); return; }
    }
    if (navigator.vibrate) navigator.vibrate(25);
    tus.classList.add("basildi");
    setTimeout(function () { tus.classList.remove("basildi"); }, 140);
    if (tus.dataset.tur === "GALERI") { galeriAc(); return; }
    gonder("/bas/" + tus.dataset.no).then(function (tamam) {
      durumAl();
      if (tamam && tus.dataset.tur === "EKRAN") sonFotoGoster();
    });
  });
});

const bul = function (id) { return document.getElementById(id); };
let fotolar = [], sira = 0, fotoSayaci = 0;

async function fotoListesi() {
  try {
    fotolar = await (await fetch("/galeri")).json();
  } catch (hata) {
    fotolar = [];
    bildir(KOPUK, 4000);
  }
}

// "ekran 2026-12-30 04-15-09.png" -> "30 Aralık 04:15"
function fotoAdi(ad) {
  const p = ad.match(/(\\d{4})-(\\d\\d)-(\\d\\d) (\\d\\d)-(\\d\\d)/);
  if (!p) return ad;
  return new Date(p[1], p[2] - 1, p[3]).toLocaleDateString("tr-TR", { day: "numeric", month: "long" }) +
    " " + p[4] + ":" + p[5];
}

function buyut(no) {
  sira = no;
  const ad = fotolar[sira], adres = "/foto/" + encodeURIComponent(ad);
  bul("buyukresim").src = adres;
  bul("indir").href = adres;
  bul("indir").download = ad;
  bul("yenisi").disabled = sira === 0;
  bul("eskisi").disabled = sira === fotolar.length - 1;
  bul("buyuk").hidden = false;
}

async function galeriAc() {
  await fotoListesi();
  const liste = bul("galliste");
  liste.textContent = "";
  fotolar.forEach(function (ad, no) {
    const dugme = document.createElement("button");
    const resim = document.createElement("img");
    const yazi = document.createElement("span");
    resim.loading = "lazy";
    resim.alt = "";
    resim.src = "/kucuk/" + encodeURIComponent(ad);
    yazi.textContent = fotoAdi(ad);
    dugme.append(resim, yazi);
    dugme.addEventListener("click", function () { buyut(no); });
    liste.appendChild(dugme);
  });
  bul("galbos").hidden = fotolar.length > 0;
  liste.hidden = fotolar.length === 0;
  bul("galeri").hidden = false;
}

async function sonFotoGoster() {
  await fotoListesi();
  if (!fotolar.length) return;
  bul("sonfoto").querySelector("img").src = "/kucuk/" + encodeURIComponent(fotolar[0]);
  bul("sonfoto").hidden = false;
  clearTimeout(fotoSayaci);
  fotoSayaci = setTimeout(function () { bul("sonfoto").hidden = true; }, 5000);
}

bul("sonfoto").addEventListener("click", function () { bul("sonfoto").hidden = true; buyut(0); });
bul("galkapat").addEventListener("click", function () { bul("galeri").hidden = true; });
bul("buyukkapat").addEventListener("click", function () { bul("buyuk").hidden = true; });
bul("yenisi").addEventListener("click", function () { if (sira > 0) buyut(sira - 1); });
bul("eskisi").addEventListener("click", function () { if (sira < fotolar.length - 1) buyut(sira + 1); });

// ---- tuş düzenleme: basılı tutunca açılır
let duzen = false, secili = null, basiliSayaci = 0, uzunBasildi = false, basX = 0, basY = 0;
let kayitSirasi = Promise.resolve(), sifirSayaci = 0;

function sec(tus) {
  if (secili) secili.classList.remove("secili");
  secili = tus;
  if (secili) secili.classList.add("secili");
  document.getElementById("gizle").disabled = !secili;
}

function duzenAc(tus) {
  duzen = true;
  document.body.classList.add("duzen");
  document.getElementById("duzenpanel").hidden = false;
  if (macVar) { panelIstendi = false; panelCiz(); }
  sec(tus);
  if (navigator.vibrate) navigator.vibrate(60);
}

function duzenKapat() {
  duzen = false;
  sec(null);
  document.body.classList.remove("duzen");
  document.getElementById("duzenpanel").hidden = true;
  if (macVar) { panelIstendi = true; panelCiz(); }
}

function duzenGonder(veri) {
  kayitSirasi = kayitSirasi.then(async function () {
    const cevap = await fetch("/duzen", { method: "POST", headers: { "X-Deck": "1" }, body: JSON.stringify(veri) });
    if (!cevap.ok) bildir(await cevap.text(), 5000);
  }).catch(function () { bildir(KOPUK, 4000); });
  return kayitSirasi;
}

function duzenKaydet() {
  const adlar = function (id) {
    return Array.from(document.getElementById(id).querySelectorAll(".tus"), function (t) { return t.dataset.ad; });
  };
  duzenGonder({ ust: adlar("tuslar"), alt: adlar("eylemler"), gizli: adlar("gizliler") });
}

function duzenDokun(tus) {
  if (tus.parentNode.id === "gizliler") {  // gizlenen tuş geri gelir
    document.getElementById(tus.dataset.grup === "alt" ? "eylemler" : "tuslar").appendChild(tus);
    sec(null);
  } else if (!secili || secili === tus) {
    sec(secili ? null : tus);
    return;
  } else {  // iki tuş yer değiştirir
    const iz = document.createComment("");
    secili.replaceWith(iz);
    tus.replaceWith(secili);
    iz.replaceWith(tus);
    sec(null);
  }
  duzenKaydet();
}

document.addEventListener("pointerdown", function () { uzunBasildi = false; }, true);
document.addEventListener("contextmenu", function (olay) { olay.preventDefault(); });
document.querySelectorAll(".tus[data-ad]").forEach(function (tus) {
  tus.addEventListener("pointerdown", function (olay) {
    clearTimeout(basiliSayaci);
    if (duzen) return;
    basX = olay.clientX;
    basY = olay.clientY;
    basiliSayaci = setTimeout(function () { uzunBasildi = true; duzenAc(tus); }, 600);
  });
  ["pointerup", "pointercancel", "pointerleave"].forEach(function (olayAdi) {
    tus.addEventListener(olayAdi, function () { clearTimeout(basiliSayaci); });
  });
  tus.addEventListener("pointermove", function (olay) {
    if (Math.abs(olay.clientX - basX) + Math.abs(olay.clientY - basY) > 20) clearTimeout(basiliSayaci);
  });
});

document.getElementById("gizle").addEventListener("click", function () {
  if (!secili) return;
  if (document.querySelectorAll("#tuslar .tus, #eylemler .tus").length <= 1) {
    bildir("Son tuş gizlenemez");
    return;
  }
  const tus = secili;
  sec(null);
  document.getElementById("gizliler").appendChild(tus);
  duzenKaydet();
});
document.getElementById("bitti").addEventListener("click", duzenKapat);
document.getElementById("sifirla").addEventListener("click", function () {
  const dugme = this;
  if (!sifirSayaci) {  // yanlışlıkla sıfırlanmasın diye iki kez dokunulur
    dugme.textContent = "Emin misin?";
    sifirSayaci = setTimeout(function () { sifirSayaci = 0; dugme.textContent = "Sıfırla"; }, 3000);
    return;
  }
  duzenGonder({}).then(function () { location.reload(); });
});

// ---- müzik: süre çubuğu ve detaylı ekran
let parcaBilgi = null, parcaAni = 0, sariliyor = false;

function sureYaz(sn) {
  sn = Math.max(0, Math.floor(sn));
  const s = Math.floor(sn / 3600), d = Math.floor(sn / 60) % 60, ss = String(sn % 60).padStart(2, "0");
  return s ? s + ":" + String(d).padStart(2, "0") + ":" + ss : d + ":" + ss;
}

function simdikiKonum() {
  if (!parcaBilgi) return 0;
  const gecen = parcaBilgi.caliyor ? (Date.now() - parcaAni) / 1000 : 0;
  return Math.min(parcaBilgi.sure || 0, (parcaBilgi.konum || 0) + gecen);
}

function ilerlemeCiz() {
  const sure = parcaBilgi && parcaBilgi.sure || 0, konum = simdikiKonum();
  bul("ilerleme").hidden = !sure;
  bul("msarma").hidden = !sure;
  if (!sure) return;
  const oran = konum / sure * 100;
  bul("dolan").style.width = oran + "%";
  bul("gecen").textContent = sureYaz(konum);
  bul("toplam").textContent = bul("mtoplam").textContent = sureYaz(sure);
  if (sariliyor) return;
  bul("sar").max = Math.floor(sure);
  bul("sar").value = Math.floor(konum);
  bul("sar").style.setProperty("--dolu", oran + "%");
  bul("mgecen").textContent = sureYaz(konum);
}

function parcaGoster(c) {
  parcaBilgi = c;
  parcaAni = Date.now();
  bul("msarki").textContent = c ? c.sarki : "Şu an bir şey çalmıyor";
  bul("msanatci").textContent = c && c.sanatci || "";
  bul("malbum").textContent = c && c.album ? "Albüm: " + c.album : "";
  bul("mkaynak").textContent = c && c.kaynak ? c.kaynak + (c.caliyor ? " çalıyor" : " duraklatıldı") : "Şu an çalıyor";
  bul("muzik").classList.toggle("durdu", !c || !c.caliyor);
  bul("karistir").disabled = !c || c.karisik === null || c.karisik === undefined;
  bul("karistir").classList.toggle("acik", !!(c && c.karisik));
  bul("tekrar").disabled = !c || !c.tekrar;
  bul("tekrar").classList.toggle("acik", !!c && (c.tekrar === "List" || c.tekrar === "Track"));
  bul("tekrar").classList.toggle("tek", !!c && c.tekrar === "Track");
  const no = c && c.kapak;
  if (no) bul("mresim").src = "/kapak/" + no;
  bul("mresim").hidden = !no;
  bul("muzik").style.setProperty("--resim", no ? "url(/kapak/" + no + ")" : "none");
  ilerlemeCiz();
}

setInterval(ilerlemeCiz, 500);
document.querySelector(".parca").addEventListener("click", function () { bul("muzik").hidden = false; });
bul("muzikkapat").addEventListener("click", function () { bul("muzik").hidden = true; });
document.querySelectorAll("[data-m]").forEach(function (dugme) {
  dugme.addEventListener("click", function () { document.querySelector('[data-tur="' + dugme.dataset.m + '"]').click(); });
});
["karistir", "tekrar"].forEach(function (ne) {
  bul(ne).addEventListener("click", function () { gonder("/medya/" + ne, true).then(durumAl); });
});
bul("sar").addEventListener("input", function () {
  sariliyor = true;
  bul("sar").style.setProperty("--dolu", bul("sar").value / bul("sar").max * 100 + "%");
  bul("mgecen").textContent = sureYaz(bul("sar").value);
});
bul("sar").addEventListener("change", async function () {
  const hedef = Number(bul("sar").value);
  if (await gonder("/medya/sar/" + hedef, true) && parcaBilgi) { parcaBilgi.konum = hedef; parcaAni = Date.now(); }
  sariliyor = false;
  ilerlemeCiz();
});

function yaz(id, metin) { document.getElementById(id).textContent = metin; }

function sesGoster(deger) {
  kaydirici.value = deger;
  kaydirici.style.setProperty("--dolu", deger + "%");
  document.getElementById("sesyazi").textContent = deger + "%";
}

kaydirici.addEventListener("input", async function () {
  sonDokunma = Date.now();
  sesGoster(kaydirici.value);
  bekleyen = kaydirici.value;
  if (gonderiliyor) return;
  gonderiliyor = true;
  while (bekleyen !== null) {
    const deger = bekleyen;
    bekleyen = null;
    await gonder("/ses/" + deger, true);
  }
  gonderiliyor = false;
});

function olcumGoster(ad, isi, yuk) {
  const kutu = document.getElementById(ad);
  kutu.querySelector(".isi").textContent = isi === null ? "–" : Math.round(isi) + "°";
  kutu.querySelector(".yuk").textContent = yuk === null ? "Yük –" : "Yük %" + Math.round(yuk);
  // halka: 30°C boş, 95°C dolu
  const oran = isi === null ? 0 : Math.max(0, Math.min(1, (isi - 30) / 65));
  const halka = kutu.querySelector(".halka");
  halka.style.setProperty("--oran", oran * 75 + "%");
  halka.style.setProperty("--renk", isi === null ? "#30343f" : isi < 65 ? "#46d68a" : isi < 80 ? "#ffb02e" : "#ff5a4f");
}

const kapak = document.getElementById("kapak");
let kapakNo = null;
function kapakGoster(no) {
  if ((no || null) === kapakNo) return;
  kapakNo = no || null;
  if (kapakNo) kapak.src = "/kapak/" + kapakNo;
  kapak.hidden = !kapakNo;
  document.getElementById("calan").style.setProperty(
    "--resim", kapakNo ? "url(/kapak/" + kapakNo + ")" : "none");
}

// CS2'de maç başlayınca bütün ekran oyun göstergesine döner
const macDugme = document.getElementById("macdugme");
let macVar = false, panelIstendi = true;
function panelCiz() {
  const acik = macVar && panelIstendi;
  document.getElementById("hud").hidden = !acik;
  // alt sıradaki tuşlar (mikrofon, klip...) maç ekranına taşınır, sonra geri döner
  const eylemler = document.getElementById("eylemler");
  const yer = document.getElementById(acik ? "hudtuslar" : "sol");
  if (eylemler.parentNode !== yer) yer.appendChild(eylemler);
  macDugme.hidden = !macVar;
  document.getElementById("baglanti").hidden = macVar;
  macDugme.textContent = "Maç";
}
// oyun görseli ve logosu senin bilgisayarındaki Steam'den gelir
(function () {
  const tus = document.querySelector('[data-ad="cs2"]');
  if (tus) document.body.style.setProperty("--cs2resim", "url(/arka/" + tus.dataset.no + ")");
  const logo = document.getElementById("cslogo");
  logo.onload = function () { logo.hidden = false; document.getElementById("csad").hidden = true; };
  logo.src = "/cs2logo";
})();
macDugme.addEventListener("click", function () { panelIstendi = true; panelCiz(); });
document.getElementById("hudtus").addEventListener("click", function () { panelIstendi = false; panelCiz(); });

const KURUKAFA = '<svg viewBox="0 0 24 24"><path d="M12 2C6.500 2 3 5.700 3 10.500c0 2.700 1.200 4.700 3 6V20h3v-2h2v2h2v-2h2v2h3v-3.500c1.800-1.300 3-3.300 3-6C21 5.700 17.500 2 12 2zM8.500 13.500a2.500 2.500 0 1 1 0-5 2.500 2.500 0 0 1 0 5zm7 0a2.500 2.500 0 1 1 0-5 2.500 2.500 0 0 1 0 5z"/></svg>';

function macOlayi(m, biliniyor) {  // ortadaki yazı: [metin, renk]
  if (m.bitti) return ["Maç bitti", "#ece7d3"];
  if (m.bomba === "planted") return ["Bomba kuruldu", "#ff5146"];
  if (m.bomba === "defused") return ["Bomba imha edildi", "#8cc4f4"];
  if (m.bomba === "exploded") return ["Bomba patladı", "#f2bd4c"];
  if (m.les >= 5) return ["ACE!", "#ffc93c"];
  if (m.evre === "over" && m.kazanan) {
    if (!biliniyor) return [m.kazanan + " turu aldı", "#ece7d3"];
    return m.kazanan === m.takim ? ["Tur sizin", "#9be36f"] : ["Tur rakibin", "#ff5146"];
  }
  if (m.isinma) return ["Isınma", "#ece7d3"];
  if (m.can === 0) return ["Öldün", "#ff5146"];
  if (m.evre === "freezetime") return ["Satın alma zamanı", "#9be36f"];
  return null;
}

function macGoster(m) {
  if (!!m !== macVar) { macVar = !!m; panelIstendi = !duzen; panelCiz(); }
  if (!m) return;
  const biliniyor = m.takim === "CT" || m.takim === "T";
  const bizT = m.takim === "T";
  const sayi = function (d) { return typeof d === "number" ? d : "–"; };
  yaz("harita", m.harita);
  yaz("tur", "Tur " + m.tur);
  document.getElementById("bizkutu").className = "takimpuan " + (bizT ? "te" : "ct");
  document.getElementById("rakipkutu").className = "takimpuan " + (bizT ? "ct" : "te");
  yaz("biz", bizT ? m.t : m.ct);
  yaz("rakip", bizT ? m.ct : m.t);
  yaz("bizad", biliniyor ? "Biz (" + m.takim + ")" : "CT");
  yaz("rakipad", biliniyor ? "Rakip (" + (bizT ? "CT" : "T") + ")" : "T");
  yaz("para", typeof m.para === "number" ? "$" + m.para : "");
  for (const ad of ["oldurme", "asist", "olum", "can", "zirh"]) yaz(ad, sayi(m[ad]));
  document.querySelector("#cancubuk i").style.width = (m.can || 0) + "%";

  document.getElementById("gecmis").innerHTML = (m.gecmis || []).slice(-30).map(function (g) {
    return '<i class="' + (g === "t" ? "te" : "ct") + '"></i>';
  }).join("");
  let lesler = "";
  for (let i = 0; i < Math.min(m.les || 0, 8); i++)
    lesler += i < (m.kafa || 0) ? KURUKAFA.replace("<svg", '<svg class="kafadan"') : KURUKAFA;
  document.getElementById("lesler").innerHTML = lesler;

  const olay = macOlayi(m, biliniyor);
  const kutu = document.getElementById("olay");
  kutu.hidden = !olay;
  if (olay) { kutu.textContent = olay[0]; kutu.style.setProperty("--olayrenk", olay[1]); kutu.style.color = olay[1]; }
  document.querySelector(".hudorta").classList.toggle("olayli", !!olay);

  const hud = document.getElementById("hud");
  hud.classList.toggle("kurulu", m.bomba === "planted");
  hud.classList.toggle("yaniyor", m.yanma > 0);
  hud.classList.toggle("azcan", typeof m.can === "number" && m.can <= 25);
  document.getElementById("hudflas").style.opacity = Math.min(m.flas || 0, 255) / 255 * 0.92;
  document.getElementById("hudetki").style.background =
    "rgba(150,155,160," + Math.min(m.duman || 0, 255) / 255 * 0.7 + ")";

  yaz("silah", m.doluyor ? m.silah + " dolduruluyor" : m.silah || "");
  yaz("sarjor", typeof m.sarjor === "number" ? m.sarjor : "");
  yaz("yedek", typeof m.yedek === "number" ? "/ " + m.yedek : "");
  document.querySelector(".mermi").classList.toggle("az", typeof m.sarjor === "number" && m.sarjor <= 5);
  const cep = document.getElementById("ceptekiler");
  const esyalar = (m.bombalar || []).slice();
  if (m.c4) esyalar.push("C4 sende");
  if (m.kit) esyalar.push("İmha kiti");
  cep.textContent = "";
  for (const ad of esyalar) {
    const e = document.createElement("span");
    e.textContent = ad;
    if (ad === "C4 sende" || ad === "İmha kiti") e.className = "onemli";
    cep.appendChild(e);
  }
}

// maçtayken can ve mermi gecikmesin diye yarım saniyede bir sorulur
async function macYokla() {
  if (macVar) {
    try { macGoster(await (await fetch("/mac")).json()); } catch (hata) {}
  }
  setTimeout(macYokla, 500);
}
macYokla();

let sayfaSurumu = null;
async function durumAl() {
  try {
    const d = await (await fetch("/durum")).json();
    if (sayfaSurumu !== null && d.surum !== sayfaSurumu) location.reload();
    sayfaSurumu = d.surum;
    try {
      const gorulen = localStorage.getItem("surum");
      if (gorulen && gorulen !== String(d.surum)) bildir("Uygulama güncellendi", 5000);
      localStorage.setItem("surum", d.surum);
    } catch (hata) {}
    if (kopuk) { kopuk = false; document.body.classList.remove("kopuk"); bildir("Bağlantı geri geldi"); }
    if (d.ses !== null && !gonderiliyor && Date.now() - sonDokunma > 2000) sesGoster(d.ses);
    document.querySelector('[data-tur="SESSIZ"]').classList.toggle("kapali", d.sessiz);
    document.getElementById("sesbolumu").classList.toggle("sessiz", !!d.sessiz);
    const mik = document.querySelector('[data-tur="MIKROFON"]');
    mik.classList.toggle("kapali", !!d.mikrofon_kapali);
    mik.querySelector("span").textContent = d.mikrofon_kapali ? "Mik. kapalı" : "Mikrofon";
    const c = d.calan;
    document.getElementById("sarki").textContent = c ? c.sarki : "Şu an bir şey çalmıyor";
    document.getElementById("sanatci").textContent = !c ? "" :
      !c.caliyor ? "Duraklatıldı" : [c.sanatci, c.album].filter(Boolean).join(" · ");
    parcaGoster(c);
    document.getElementById("calan").classList.toggle("durdu", !c || !c.caliyor);
    kapakGoster(c && c.kapak);
    macGoster(d.cs2);
    olcumGoster("cpu", d.cpu_isi, d.cpu_yuk);
    olcumGoster("gpu", d.gpu_isi, d.gpu_yuk);
    lhmKapali = d.lhm === false;
    tarihYaz();
  } catch (hata) {
    kopuk = true;
    document.body.classList.add("kopuk");
    bildir(KOPUK, 0);
  }
}

async function yenile() {
  await durumAl();
  setTimeout(yenile, 2000);
}

function saat() {
  document.getElementById("saat").textContent =
    new Date().toLocaleTimeString("tr-TR", { hour: "2-digit", minute: "2-digit" });
  tarihYaz();
}

let lhmKapali = false;
function tarihYaz() {
  const t = document.getElementById("tarih");
  t.classList.toggle("uyari", lhmKapali);
  t.textContent = lhmKapali ? "Libre Monitor kapalı"
    : new Date().toLocaleDateString("tr-TR", { day: "numeric", month: "long", weekday: "long" });
}

const tam = document.getElementById("tam");
const kok = document.documentElement;
const tamIste = kok.requestFullscreen || kok.webkitRequestFullscreen;
if (navigator.standalone || matchMedia("(display-mode: standalone)").matches) tam.hidden = true;
tam.addEventListener("click", function () {
  if (document.fullscreenElement || document.webkitFullscreenElement) {
    (document.exitFullscreen || document.webkitExitFullscreen).call(document);
  } else if (tamIste) {
    tamIste.call(kok);
  } else {
    bildir("Paylaş düğmesine, sonra Ana Ekrana Ekle'ye bas", 7000);
  }
});
function tamYazi() {
  tam.textContent = document.fullscreenElement || document.webkitFullscreenElement ? "Küçült" : "Tam ekran";
}
document.addEventListener("fullscreenchange", tamYazi);
if (location.pathname === "/usb" && tamIste && !document.fullscreenElement) {
  // Bütün ekranı kaplar: ilk dokunuş (bilgisayarın yaptığı dahil) hiçbir tuşa basmaz, sadece tam ekran yapar
  const perde = document.createElement("button");
  perde.id = "perde";
  perde.textContent = "Tam ekran için dokun";
  const hazirim = function () {
    fetch("/hazir", { method: "POST", headers: { "X-Deck": "1" } }).catch(function () {});
  };
  const tekrar = setInterval(hazirim, 1500);
  perde.addEventListener("click", function () { clearInterval(tekrar); tamIste.call(kok); perde.remove(); });
  document.body.appendChild(perde);
  hazirim();
}
document.addEventListener("webkitfullscreenchange", tamYazi);

if (location.pathname === "/kiosk") tam.hidden = true;
document.getElementById("baglanti").textContent =
  location.hostname === "127.0.0.1" || location.hostname === "localhost" ? "Kablo" : "Wi-Fi";
saat();
setInterval(saat, 5000);
yenile();
</script>
</body>
</html>
"""

# Buton simgeleri
SIMGELER = {
    "nisangah": '<circle cx="12" cy="12" r="7"/><path d="M12 2v6M12 16v6M2 12h6M16 12h6"/>',
    "kilic": '<path d="M4 4h3l11 11-3 3L4 7zM20 4h-3L6 15l3 3L20 7z"/><path d="M5 16l3 3-3 3-3-3zM19 16l-3 3 3 3 3-3z"/>',
    "oyun": '<path d="M7 7h10a5 5 0 0 1 5 5v2a3.500 3.500 0 0 1-6.200 2.200L14.800 15H9.200l-1 1.200A3.500 3.500 0 0 1 2 14v-2a5 5 0 0 1 5-5z"/>'
            '<path d="M7 9.500v3M5.500 11h3M16 10h.01M18 12h.01"/>',
    "kulaklik": '<path d="M4 15v-3a8 8 0 0 1 16 0v3"/><rect x="3" y="14" width="4" height="7" rx="1.500"/>'
                '<rect x="17" y="14" width="4" height="7" rx="1.500"/>',
    "cip": '<rect x="6" y="6" width="12" height="12" rx="1.500"/><rect x="9.500" y="9.500" width="5" height="5"/>'
           '<path d="M9 2v4M15 2v4M9 18v4M15 18v4M2 9h4M2 15h4M18 9h4M18 15h4"/>',
    "oynat": '<circle cx="12" cy="12" r="10"/><path d="M10 8l6 4-6 4z"/>',
    "ses": '<path d="M3 9h4l5-4v14l-5-4H3z"/><path class="dalga" d="M16 9a4 4 0 0 1 0 6M19 6a8 8 0 0 1 0 12"/>'
           '<path class="carpi" d="M16 9l6 6M22 9l-6 6"/>',
    "mikrofon": '<rect x="9" y="2" width="6" height="12" rx="3"/><path d="M5 11a7 7 0 0 0 14 0M12 18v4M8 22h8"/>'
                '<path class="carpi" d="M3 3l18 18"/>',
    "kamera": '<path d="M3 8h4l2-3h6l2 3h4v11H3z"/><circle cx="12" cy="13" r="3.500"/>',
    "galeri": '<rect x="3" y="4" width="18" height="16" rx="3"/><circle cx="8.500" cy="9" r="1.500"/><path d="M4 18l5-5 4 4 3-3 4 4"/>',
    "klip": '<rect x="3" y="3" width="18" height="18" rx="5"/><circle cx="12" cy="12" r="4"/>',
    "onceki": '<path d="M6 5h2.4v14H6zM19 5v14L9 12z"/>',
    "durdur": '<path class="cal" d="M8 5l11 7-11 7z"/><path class="dur" d="M7 5h3.5v14H7zM13.5 5H17v14h-3.5z"/>',
    "sonraki": '<path d="M15.6 5H18v14h-2.4zM5 5l10 7-10 7z"/>',
    "balon": '<path d="M4 4h16v12H10l-5 4v-4H4z"/><path d="M8 10h.01M12 10h.01M16 10h.01"/>',
    "ampul": '<path d="M9 18h6M10 22h4M12 2a7 7 0 0 0-4 12.700c.700.600 1 1.300 1 2.300h6c0-1 .300-1.700 1-2.300A7 7 0 0 0 12 2z"/>',
    "roket": '<path d="M12 2c4 3 5 7 4 13H8C7 9 8 5 12 2zM8 12l-3 3v4l4-3M16 12l3 3v4l-4-3M10 19v2M14 19v2"/>'
             '<circle cx="12" cy="9" r="1.500"/>',
    "tasi": '<rect x="2" y="5" width="8" height="11" rx="1.500"/><rect x="14" y="5" width="8" height="11" rx="1.500"/>'
            '<path d="M7 20h10M14 17l3 3-3 3"/>',
    "uygulama": '<rect x="4" y="4" width="16" height="16" rx="4"/><path d="M9 12h6M12 9v6"/>',
}


def tus_html(no, yazili=True, grup=""):
    ad, hedef, renk, simge = TUMU[no]
    yazi = f"<span>{html.escape(ad)}</span>" if yazili else ""
    tema, resimler, kimlik = "", "", ""
    if yazili:  # müzik tuşlarında görsel yok, düzenlenmez
        tema = " t-" + kisa_ad(ad)
        kimlik = f'data-ad="{kisa_ad(ad)}" data-grup="{grup}" '
        resimler = "".join(
            f'<img class="{sinif}" src="/{yol}/{no}" alt="" onerror="this.remove()" '
            f'onload="this.parentNode.classList.add(\'{ek}\')">'
            for sinif, yol, ek in (("arka", "arka", "resimli"), ("logo", "simge", "logolu")))
    return (
        f'<button class="tus{tema}" data-no="{no}" {kimlik}data-tur="{html.escape(hedef)}" '
        f'aria-label="{html.escape(ad)}" style="--renk:{renk};--isik:{renk}55">'
        f'{resimler}<svg viewBox="0 0 24 24" aria-hidden="true">{SIMGELER.get(simge, SIMGELER["uygulama"])}</svg>'
        f'{yazi}</button>'
    )


# ---------------- Tuş düzeni (telefondan değiştirilir) ----------------

DUZEN_DOSYASI = os.path.join(os.path.dirname(os.path.abspath(__file__)), "tus_duzeni.json")


def tus_duzeni():
    """Hangi tuş üstte, altta ya da gizli: {"ust": [numaralar], "alt": [...], "gizli": [...]}"""
    n, m = len(BUTONLAR), len(BUTONLAR) + len(EYLEMLER)
    varsayilan = {"ust": [*range(n), *range(m + len(MEDYA), len(TUMU))], "alt": list(range(n, m))}
    numara = {kisa_ad(TUMU[i][0]): i for i in varsayilan["ust"] + varsayilan["alt"]}
    try:
        with open(DUZEN_DOSYASI, encoding="utf-8") as dosya:
            kayit = json.load(dosya)
    except (OSError, ValueError):
        kayit = {}
    sonuc, kullanilan = {"gizli": [], "ust": [], "alt": []}, set()
    for grup, liste in sonuc.items():
        kayitli = kayit.get(grup) if isinstance(kayit, dict) else None
        for ad in kayitli if isinstance(kayitli, list) else []:
            no = numara.get(ad) if isinstance(ad, str) else None
            if no is not None and no not in kullanilan:
                liste.append(no)
                kullanilan.add(no)
    for grup in ("ust", "alt"):  # kayıtta olmayan (yeni eklenen) tuşlar yerine gelir
        sonuc[grup] += [no for no in varsayilan[grup] if no not in kullanilan]
    return sonuc


def duzen_kaydet(veri):
    """Telefondan gelen düzeni saklar. Boş gelirse ilk haline döner."""
    if not isinstance(veri, dict):
        raise ValueError("geçersiz düzen")
    if not veri:
        if os.path.exists(DUZEN_DOSYASI):
            os.remove(DUZEN_DOSYASI)
        return
    temiz = {g: [a for a in veri.get(g, []) if isinstance(a, str)][:50] for g in ("ust", "alt", "gizli")}
    with open(DUZEN_DOSYASI + ".yeni", "w", encoding="utf-8") as dosya:
        json.dump(temiz, dosya)
    os.replace(DUZEN_DOSYASI + ".yeni", DUZEN_DOSYASI)


def sayfa():
    n = len(BUTONLAR) + len(EYLEMLER)
    duzen = tus_duzeni()
    varsayilan_alt = range(len(BUTONLAR), n)

    def tuslar(numaralar):
        return "".join(tus_html(i, grup="alt" if i in varsayilan_alt else "ust") for i in numaralar)

    return (SAYFA
            .replace("__BUTONLAR__", tuslar(duzen["ust"]))
            .replace("__EYLEMLER__", tuslar(duzen["alt"]))
            .replace("__GIZLILER__", tuslar(duzen["gizli"]))
            .replace("__MEDYA__", "".join(tus_html(i, False) for i in range(n, n + len(MEDYA)))))


# ---------------- Program açma ----------------

def tus(kod):
    ctypes.windll.user32.keybd_event(kod, 0, 0, 0)  # tuşa bas
    ctypes.windll.user32.keybd_event(kod, 0, 2, 0)  # tuşu bırak


def one_getir():
    # Windows yeni pencereyi arkada açmasın diye (Alt tuşuna bir kez dokunur)
    try:
        tus(0x12)
        ctypes.windll.user32.AllowSetForegroundWindow(-1)
    except Exception:
        pass


OZEL_TUSLAR = {"CTRL": 0x11, "ALT": 0x12, "SHIFT": 0x10}
MEDYA_TUSLARI = {"ONCEKI": 0xB1, "OYNAT": 0xB3, "SONRAKI": 0xB0}


def tus_kodlari(metin):
    """'ALT+F9' gibi bir yazıyı Windows tuş kodlarına çevirir."""
    kodlar = []
    for ad in metin.upper().replace(" ", "").split("+"):
        if ad in OZEL_TUSLAR:
            kodlar.append(OZEL_TUSLAR[ad])
        elif ad.startswith("F") and ad[1:].isdigit():
            kodlar.append(0x6F + int(ad[1:]))
        elif len(ad) == 1 and ad.isalnum():
            kodlar.append(ord(ad))
        else:
            raise ValueError("Tanınmayan tuş: " + ad)
    return kodlar


def tus_birlikte(kodlar):
    """Tuşlara birlikte basar, kısa süre tutar, bırakır."""
    u = ctypes.windll.user32
    for kod in kodlar:
        u.keybd_event(kod, u.MapVirtualKeyW(kod, 0), 0, 0)
    time.sleep(0.12)  # bazı programlar çok kısa basışı görmez
    for kod in reversed(kodlar):
        u.keybd_event(kod, u.MapVirtualKeyW(kod, 0), 2, 0)


def klip_al():
    tus_birlikte(tus_kodlari(MEDAL_TUSU))
    try:
        liste = subprocess.run(["tasklist", "/FI", "IMAGENAME eq Medal.exe", "/NH"],
                               capture_output=True, text=True, errors="ignore", timeout=4,
                               creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0)).stdout
    except Exception:
        liste = None
    if liste is not None and "medal.exe" not in liste.lower():
        return "Medal açık görünmüyor. Önce Medal'ı aç."
    return f"Medal'a klip tuşu gönderildi ({MEDAL_TUSU})"


def resimler_klasoru():
    yol = ctypes.create_unicode_buffer(260)
    ctypes.windll.shell32.SHGetFolderPathW(None, 0x27, None, 0, yol)  # OneDrive'daysa onu bulur
    return yol.value or os.path.join(os.path.expanduser("~"), "Pictures")


def png_yaz(yol, en, boy, bgrx):
    """Ham ekran piksellerini PNG dosyası olarak kaydeder."""
    rgb = bytearray(en * boy * 3)
    rgb[0::3], rgb[1::3], rgb[2::3] = bgrx[2::4], bgrx[1::4], bgrx[0::4]
    satir = en * 3
    ham = b"".join(b"\0" + rgb[y * satir:(y + 1) * satir] for y in range(boy))

    def parca(tur, veri):
        return struct.pack(">I", len(veri)) + tur + veri + struct.pack(">I", zlib.crc32(tur + veri))

    with open(yol, "wb") as dosya:
        dosya.write(b"\x89PNG\r\n\x1a\n"
                    + parca(b"IHDR", struct.pack(">IIBBBBB", en, boy, 8, 2, 0, 0, 0))
                    + parca(b"IDAT", zlib.compress(ham, 4))
                    + parca(b"IEND", b""))


def ekran_piksel():
    """Ana ekranın görüntüsünü (en, boy, pikseller) olarak alır."""
    user32, gdi32 = ctypes.WinDLL("user32"), ctypes.WinDLL("gdi32")
    hdc, bmp, sayi_ = wintypes.HDC, wintypes.HBITMAP, ctypes.c_int
    user32.GetDC.argtypes, user32.GetDC.restype = [wintypes.HWND], hdc
    user32.ReleaseDC.argtypes = [wintypes.HWND, hdc]
    gdi32.CreateCompatibleDC.argtypes, gdi32.CreateCompatibleDC.restype = [hdc], hdc
    gdi32.CreateCompatibleBitmap.argtypes, gdi32.CreateCompatibleBitmap.restype = [hdc, sayi_, sayi_], bmp
    gdi32.SelectObject.argtypes, gdi32.SelectObject.restype = [hdc, wintypes.HANDLE], wintypes.HANDLE
    gdi32.BitBlt.argtypes = [hdc, sayi_, sayi_, sayi_, sayi_, hdc, sayi_, sayi_, wintypes.DWORD]
    gdi32.GetDIBits.argtypes = [hdc, bmp, wintypes.UINT, wintypes.UINT,
                                ctypes.c_void_p, ctypes.c_void_p, wintypes.UINT]
    gdi32.DeleteObject.argtypes = [wintypes.HANDLE]
    gdi32.DeleteDC.argtypes = [hdc]

    user32.SetProcessDPIAware()  # ekran ölçeklemesi açıksa da tam ekranı al
    en, boy = user32.GetSystemMetrics(0), user32.GetSystemMetrics(1)
    ekran = user32.GetDC(None)
    bellek = gdi32.CreateCompatibleDC(ekran)
    resim = gdi32.CreateCompatibleBitmap(ekran, en, boy)
    try:
        eski = gdi32.SelectObject(bellek, resim)
        tamam = gdi32.BitBlt(bellek, 0, 0, en, boy, ekran, 0, 0, 0x00CC0020 | 0x40000000)
        gdi32.SelectObject(bellek, eski)
        bilgi = ctypes.create_string_buffer(
            struct.pack("<IiiHHIIiiII", 40, en, -boy, 1, 32, 0, 0, 0, 0, 0, 0), 52)
        pikseller = ctypes.create_string_buffer(en * boy * 4)
        if not tamam or gdi32.GetDIBits(ekran, resim, 0, boy, pikseller, bilgi, 0) != boy:
            raise OSError("ekran okunamadı")
        return en, boy, pikseller.raw
    finally:
        gdi32.DeleteObject(resim)
        gdi32.DeleteDC(bellek)
        user32.ReleaseDC(None, ekran)


def ekran_foto():
    en, boy, pikseller = ekran_piksel()
    klasor = os.path.join(resimler_klasoru(), "Telefon Deck")
    os.makedirs(klasor, exist_ok=True)
    png_yaz(os.path.join(klasor, time.strftime("ekran %Y-%m-%d %H-%M-%S.png")), en, boy, pikseller)
    return "Kaydedildi: Resimler > Telefon Deck"


# ---------------- Galeri ----------------

KUCUK_RESIMLER = {}


def galeri_klasoru():
    return os.path.join(resimler_klasoru(), "Telefon Deck")


def galeri_listesi():
    """Ekran görüntülerinin adları, en yenisi başta."""
    try:
        adlar = [a for a in os.listdir(galeri_klasoru()) if a.lower().endswith(".png")]
    except OSError:
        return []
    return sorted(adlar, reverse=True)[:60]


def kucuk_resim(veri, hedef_en=320):
    """Bu programın kaydettiği PNG'den küçüğünü üretir; başka türlü PNG ise None."""
    if veri[:8] != b"\x89PNG\r\n\x1a\n":
        return None
    en, boy, bit, renk, _, _, gecme = struct.unpack(">IIBBBBB", veri[16:29])
    if (bit, renk, gecme) != (8, 2, 0):
        return None
    yer, sikisik = 8, []
    while yer + 8 <= len(veri):
        uzunluk = struct.unpack(">I", veri[yer:yer + 4])[0]
        if veri[yer + 4:yer + 8] == b"IDAT":
            sikisik.append(veri[yer + 8:yer + 8 + uzunluk])
        yer += uzunluk + 12
    ham = zlib.decompress(b"".join(sikisik))
    satir = en * 3 + 1
    if len(ham) != satir * boy or any(ham[::satir]):
        return None
    adim = max(1, en // hedef_en)
    yeni_en, satirlar = len(range(0, en, adim)), []
    for y in range(0, boy, adim):
        kaynak = ham[y * satir + 1:(y + 1) * satir]
        hedef = bytearray(yeni_en * 3)
        for renk_no in range(3):
            hedef[renk_no::3] = kaynak[renk_no::3 * adim]
        satirlar.append(b"\0" + hedef)

    def parca(tur, icerik):
        return struct.pack(">I", len(icerik)) + tur + icerik + struct.pack(">I", zlib.crc32(tur + icerik))

    return (b"\x89PNG\r\n\x1a\n" + parca(b"IHDR", struct.pack(">IIBBBBB", yeni_en, len(satirlar), 8, 2, 0, 0, 0))
            + parca(b"IDAT", zlib.compress(b"".join(satirlar), 6)) + parca(b"IEND", b""))


def galeri_resmi(ad, kucuk):
    """Sadece galeri klasöründeki dosyalar verilir. Yoksa None."""
    if ad not in galeri_listesi():
        return None
    if kucuk and ad in KUCUK_RESIMLER:
        return KUCUK_RESIMLER[ad]
    try:
        with open(os.path.join(galeri_klasoru(), ad), "rb") as dosya:
            veri = dosya.read()
    except OSError:
        return None
    if not kucuk:
        return veri
    try:
        KUCUK_RESIMLER[ad] = kucuk_resim(veri) or veri
    except (zlib.error, struct.error):  # yarım ya da bozuk dosya
        return None
    while len(KUCUK_RESIMLER) > 80:
        KUCUK_RESIMLER.pop(next(iter(KUCUK_RESIMLER)))
    return KUCUK_RESIMLER[ad]


def kisayol_bul(ad):
    """Başlat menüsünde adı 'ad' ile başlayan programın kısayolunu bulur."""
    adaylar = []
    for degisken in ("APPDATA", "ProgramData"):
        kok = os.environ.get(degisken)
        if not kok:
            continue
        for klasor, _, dosyalar in os.walk(os.path.join(kok, "Microsoft", "Windows", "Start Menu", "Programs")):
            for dosya in dosyalar:
                kucuk = dosya.lower()
                if kucuk.startswith(ad) and kucuk.endswith(".lnk") and "uninstall" not in kucuk:
                    adaylar.append(os.path.join(klasor, dosya))
    return min(adaylar, key=lambda yol: len(os.path.basename(yol)), default=None)


def diger_ekrana_tasi():
    """Açık pencereyi diğer monitöre gönderir (Windows + Shift + Sağ ok)."""
    u = ctypes.windll.user32
    tuslar = [(0x5B, 1), (0x10, 0), (0x27, 1)]  # (tuş, genişletilmiş tuş mu)
    for kod, ek in tuslar:
        u.keybd_event(kod, u.MapVirtualKeyW(kod, 0), ek, 0)
    time.sleep(0.05)
    for kod, ek in reversed(tuslar):
        u.keybd_event(kod, u.MapVirtualKeyW(kod, 0), ek | 2, 0)


mikrofon_kapali = False  # Discord'dan okunamıyor, tuşa her basışta değişir


def calistir(hedef):
    global mikrofon_kapali
    if hedef == "SESSIZ":
        tus(0xAD)
    elif hedef in MEDYA_TUSLARI:
        if not medya_komutu(hedef):
            tus(MEDYA_TUSLARI[hedef])
    elif hedef == "MIKROFON":
        tus_birlikte(tus_kodlari(DISCORD_MIKROFON_TUSU))
        mikrofon_kapali = not mikrofon_kapali
        return "Mikrofon kapalı" if mikrofon_kapali else "Mikrofon açık"
    elif hedef == "EKRAN":
        return ekran_foto()
    elif hedef == "GALERI":
        return "Galeri telefonda açılır"
    elif hedef == "KLIP":
        return klip_al()
    elif hedef == "DIGER_EKRAN":
        diger_ekrana_tasi()
    elif hedef == "DONANIMARSIVI":
        return donanim_arsivi_ac()
    elif hedef.startswith("UYGULAMA:"):
        uygulama_ac(hedef.split(":", 1)[1])
    elif hedef == "ANTIGRAVITY":
        kisayol = kisayol_bul("antigravity")
        if not kisayol:
            raise FileNotFoundError("Başlat menüsünde Antigravity yok")
        one_getir()
        os.startfile(kisayol)
    elif hedef == "LOL":
        one_getir()
        lol_ac()
    else:
        one_getir()
        os.startfile(hedef)
        if hedef in ONE_ALINACAK:
            threading.Thread(target=pencereyi_one_al, args=(ONE_ALINACAK[hedef],), daemon=True).start()


def lol_ac():
    """League of Legends'ı Riot Client üzerinden açar (kurulu olduğu yeri kendisi bulur)."""
    liste = os.path.join(os.environ.get("ProgramData", r"C:\ProgramData"),
                         "Riot Games", "RiotClientInstalls.json")
    yol = None
    try:
        with open(liste, encoding="utf-8") as dosya:
            veri = json.load(dosya)
        yol = veri.get("rc_default") or veri.get("rc_live")
    except (OSError, ValueError):
        pass
    if not yol or not os.path.exists(yol):
        yol = r"C:\Riot Games\Riot Client\RiotClientServices.exe"
    if not os.path.exists(yol):
        raise FileNotFoundError("League of Legends bu bilgisayarda bulunamadı")
    subprocess.Popen([yol, "--launch-product=league_of_legends", "--launch-patchline=live"],
                     stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


UYGULAMA_KIMLIKLERI = {}


def uygulama_listesi():
    """Başlat menüsündeki bütün uygulamalar (Microsoft Store uygulamaları dahil)."""
    komut = "[Console]::OutputEncoding=[Text.Encoding]::UTF8; Get-StartApps | ConvertTo-Json -Compress"
    try:
        cikti = subprocess.run(["powershell", "-NoProfile", "-Command", komut],
                               capture_output=True, encoding="utf-8", errors="replace", timeout=15,
                               creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0)).stdout
        liste = json.loads(cikti.lstrip("\ufeff"))
    except (subprocess.SubprocessError, ValueError):
        raise OSError("uygulama listesi alınamadı")
    return liste if isinstance(liste, list) else [liste]


def uygulama_sec(liste, ad):
    adlar = [(str(u.get("Name", "")).lower(), u.get("AppID")) for u in liste]
    for isim, kimlik in adlar:
        if isim == ad:
            return kimlik
    adaylar = [(isim, kimlik) for isim, kimlik in adlar
               if isim.startswith(ad + " ")
               and not any(x in isim for x in ("uninstall", "code", "atlas"))]
    return min(adaylar, key=lambda a: len(a[0]))[1] if adaylar else None


def uygulama_ac(ad):
    kimlik = UYGULAMA_KIMLIKLERI.get(ad) or uygulama_sec(uygulama_listesi(), ad)
    if not kimlik:
        raise FileNotFoundError("uygulama bilgisayarda kurulu görünmüyor")
    UYGULAMA_KIMLIKLERI[ad] = kimlik
    one_getir()
    subprocess.Popen(["explorer.exe", "shell:AppsFolder\\" + kimlik])
    threading.Thread(target=pencereyi_one_al, args=(ad + ".exe",), daemon=True).start()


def pencere_araclari():
    user32 = ctypes.WinDLL("user32")
    kernel32 = ctypes.WinDLL("kernel32")
    for ad in ("IsWindowVisible", "IsIconic", "SetForegroundWindow", "GetWindowTextLengthW"):
        getattr(user32, ad).argtypes = [wintypes.HWND]
    user32.ShowWindow.argtypes = [wintypes.HWND, ctypes.c_int]
    user32.GetWindowTextW.argtypes = [wintypes.HWND, wintypes.LPWSTR, ctypes.c_int]
    user32.GetWindowThreadProcessId.argtypes = [wintypes.HWND, ctypes.POINTER(wintypes.DWORD)]
    user32.GetForegroundWindow.restype = wintypes.HWND
    user32.MonitorFromWindow.argtypes = [wintypes.HWND, wintypes.DWORD]
    user32.MonitorFromWindow.restype = wintypes.HANDLE
    user32.GetMonitorInfoW.argtypes = [wintypes.HANDLE, ctypes.c_void_p]
    kernel32.OpenProcess.argtypes = [wintypes.DWORD, wintypes.BOOL, wintypes.DWORD]
    kernel32.OpenProcess.restype = wintypes.HANDLE
    kernel32.QueryFullProcessImageNameW.argtypes = [
        wintypes.HANDLE, wintypes.DWORD, wintypes.LPWSTR, ctypes.POINTER(wintypes.DWORD)]
    kernel32.CloseHandle.argtypes = [wintypes.HANDLE]
    return user32, kernel32


def pencereleri_bul(user32, kernel32, exe_adi, gizli=False):
    """Adı exe_adi olan programın pencereleri: (pencere, başlık, exe yolu).
    gizli=True ise tepside saklanan pencereler de sayılır."""
    bulunan = []

    @ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)
    def bak(pencere, _):
        if not (gizli or user32.IsWindowVisible(pencere)) or not user32.GetWindowTextLengthW(pencere):
            return True
        pid = wintypes.DWORD()
        user32.GetWindowThreadProcessId(pencere, ctypes.byref(pid))
        islem = kernel32.OpenProcess(0x1000, False, pid.value)
        if islem:
            yol = ctypes.create_unicode_buffer(1024)
            boy = wintypes.DWORD(1024)
            if kernel32.QueryFullProcessImageNameW(islem, 0, yol, ctypes.byref(boy)):
                if os.path.basename(yol.value).lower() == exe_adi:
                    baslik = ctypes.create_unicode_buffer(512)
                    user32.GetWindowTextW(pencere, baslik, 512)
                    bulunan.append((pencere, baslik.value, yol.value))
            kernel32.CloseHandle(islem)
        return True

    user32.EnumWindows(bak, 0)
    return bulunan


def pencere_bul(user32, kernel32, exe_adi):
    bulunan = pencereleri_bul(user32, kernel32, exe_adi)
    # ana pencerenin başlığı "Discord" ile biter
    bulunan.sort(key=lambda b: not b[1].endswith("Discord"))
    return bulunan[0][:2] if bulunan else (None, "")


# ---------------- Spotify'da çalan şarkı ----------------

_son_sarki = None


def calan_sarki():
    """Spotify penceresinin başlığı çalarken 'Sanatçı - Şarkı' olur. Spotify kapalıysa None."""
    global _son_sarki
    user32, kernel32 = pencere_araclari()
    basliklar = [a[1] for a in pencereleri_bul(user32, kernel32, "spotify.exe", gizli=True)]
    if not basliklar:
        _son_sarki = None
        return None
    for baslik in basliklar:
        if " - " in baslik:
            sanatci, sarki = baslik.split(" - ", 1)
            _son_sarki = {"sarki": sarki, "sanatci": sanatci}
            return dict(_son_sarki, caliyor=True)
    return dict(_son_sarki or {"sarki": "Spotify", "sanatci": ""}, caliyor=False)


# ---------------- O an ne çalıyorsa (YouTube, Spotify...) ----------------
# Windows'un medya listesi PowerShell üzerinden okunur ve yönetilir. PowerShell açık
# kalır: her satır bir komut, her cevap tek satır JSON. Çalışmazsa eski yöntem
# (Spotify pencere başlığı + klavyedeki medya tuşları) kullanılır.

MEDYA_BETIGI = r"""
$ErrorActionPreference = 'Stop'
[Console]::OutputEncoding = New-Object System.Text.UTF8Encoding $false
Add-Type -AssemblyName System.Runtime.WindowsRuntime
$yoneticiTuru = [Windows.Media.Control.GlobalSystemMediaTransportControlsSessionManager, Windows.Media.Control, ContentType=WindowsRuntime]
$bilgiTuru = [Windows.Media.Control.GlobalSystemMediaTransportControlsSessionMediaProperties, Windows.Media.Control, ContentType=WindowsRuntime]
$akisTuru = [Windows.Storage.Streams.IRandomAccessStreamWithContentType, Windows.Storage.Streams, ContentType=WindowsRuntime]
$tekrarTuru = [Windows.Media.MediaPlaybackAutoRepeatMode, Windows.Media, ContentType=WindowsRuntime]
$asTask = ([System.WindowsRuntimeSystemExtensions].GetMethods() | Where-Object { $_.Name -eq 'AsTask' -and $_.GetParameters().Count -eq 1 -and $_.GetParameters()[0].ParameterType.Name -eq 'IAsyncOperation`1' })[0]
function Bekle($islem, $tur) {
    $gorev = $asTask.MakeGenericMethod($tur).Invoke($null, @($islem))
    if (-not $gorev.Wait(2000)) { throw 'zaman asimi' }
    $gorev.Result
}
$yonetici = Bekle ($yoneticiTuru::RequestAsync()) $yoneticiTuru
while ($null -ne ($satir = [Console]::In.ReadLine())) {
    try {
        $komut, $kimlik, $deger = $satir.Split('|', 3)
        $oturumlar = @($yonetici.GetSessions())
        if ($komut -eq 'DURUM') {
            $guncel = $yonetici.GetCurrentSession()
            $liste = @()
            foreach ($o in $oturumlar) {
                try {
                    $b = Bekle ($o.TryGetMediaPropertiesAsync()) $bilgiTuru
                    $d = $o.GetPlaybackInfo()
                    $kayit = @{ kimlik = $o.SourceAppUserModelId; sarki = $b.Title; sanatci = $b.Artist
                        album = $b.AlbumTitle
                        caliyor = ($d.PlaybackStatus.ToString() -eq 'Playing')
                        karisik = $d.IsShuffleActive
                        tekrar = "$($d.AutoRepeatMode)"
                        guncel = ($null -ne $guncel -and $guncel.SourceAppUserModelId -eq $o.SourceAppUserModelId) }
                    try {
                        $t = $o.GetTimelineProperties()
                        $kayit.konum = $t.Position.TotalSeconds - $t.StartTime.TotalSeconds
                        $kayit.sure = $t.EndTime.TotalSeconds - $t.StartTime.TotalSeconds
                        $kayit.bas = $t.StartTime.TotalSeconds
                        $kayit.gecen = ([DateTimeOffset]::Now - $t.LastUpdatedTime).TotalSeconds
                    } catch {}
                    $liste += $kayit
                } catch {}
            }
            $cevap = @{ oturumlar = $liste }
        } else {
            $o = $oturumlar | Where-Object { $_.SourceAppUserModelId -eq $kimlik } | Select-Object -First 1
            $cevap = @{ tamam = $false }
            if ($null -ne $o) {
                if ($komut -eq 'OYNAT') { $cevap.tamam = Bekle ($o.TryTogglePlayPauseAsync()) ([bool]) }
                if ($komut -eq 'SONRAKI') { $cevap.tamam = Bekle ($o.TrySkipNextAsync()) ([bool]) }
                if ($komut -eq 'ONCEKI') { $cevap.tamam = Bekle ($o.TrySkipPreviousAsync()) ([bool]) }
                if ($komut -eq 'SAR') { $cevap.tamam = Bekle ($o.TryChangePlaybackPositionAsync([long]([double]::Parse($deger, [Globalization.CultureInfo]::InvariantCulture) * 10000000))) ([bool]) }
                if ($komut -eq 'KARISTIR') { $cevap.tamam = Bekle ($o.TryChangeShuffleActiveAsync($deger -eq '1')) ([bool]) }
                if ($komut -eq 'TEKRAR') { $cevap.tamam = Bekle ($o.TryChangeAutoRepeatModeAsync([Enum]::Parse($tekrarTuru, $deger))) ([bool]) }
                if ($komut -eq 'RESIM') {
                    $b = Bekle ($o.TryGetMediaPropertiesAsync()) $bilgiTuru
                    if ($null -ne $b.Thumbnail) {
                        $akis = Bekle ($b.Thumbnail.OpenReadAsync()) $akisTuru
                        $bellek = New-Object System.IO.MemoryStream
                        [System.IO.WindowsRuntimeStreamExtensions]::AsStreamForRead($akis).CopyTo($bellek)
                        $cevap = @{ tamam = $true; resim = [Convert]::ToBase64String($bellek.ToArray()) }
                    }
                }
            }
        }
        [Console]::Out.WriteLine((ConvertTo-Json $cevap -Compress -Depth 4))
    } catch {
        [Console]::Out.WriteLine((ConvertTo-Json @{ hata = "$_" } -Compress))
    }
    [Console]::Out.Flush()
}
"""

MEDYA_KOMUTU = ["powershell", "-NoProfile", "-NonInteractive", "-Command", MEDYA_BETIGI]
_medya = {"islem": None, "cevaplar": None, "hata": 0, "son": None}
_medya_kilidi = threading.Lock()


def medya_sor(komut):
    """PowerShell'e bir komut gönderir. Cevap alınamazsa None döner."""
    with _medya_kilidi:
        if _medya["hata"] >= 5:  # bu bilgisayarda çalışmıyor, boşuna deneme
            return None
        try:
            islem, sure = _medya["islem"], 5
            if islem is None or islem.poll() is not None:
                islem = subprocess.Popen(
                    MEDYA_KOMUTU, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
                    encoding="utf-8", errors="replace", creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
                cevaplar = queue.Queue()

                def oku(akis=islem.stdout, kutu=cevaplar):
                    for satir in akis:
                        kutu.put(satir)
                    kutu.put("")  # PowerShell kapandı: boşuna bekleme

                threading.Thread(target=oku, daemon=True).start()
                _medya.update(islem=islem, cevaplar=cevaplar)
                sure = 15  # PowerShell'in ilk açılışı yavaş
            islem.stdin.write(komut + "\n")
            islem.stdin.flush()
            cevap = json.loads(_medya["cevaplar"].get(timeout=sure).lstrip("\ufeff"))
            if "hata" in cevap:
                raise ValueError(cevap["hata"])
            _medya["hata"] = 0
            return cevap
        except (OSError, ValueError, queue.Empty) as hata:
            _medya["hata"] += 1
            print("Medya bilgisi alınamadı:", hata or "cevap gelmedi")
            if _medya["islem"] is not None:
                _medya["islem"].kill()
                _medya["islem"] = None
            return None


def oturum_sec():
    """Kontrol edilecek oynatıcı: çalan hangisiyse o; hepsi durduysa en son çalan."""
    cevap = medya_sor("DURUM")
    liste = cevap.get("oturumlar") if cevap else None
    liste = [o for o in liste or [] if isinstance(o, dict) and o.get("kimlik")]
    if not liste:
        return None
    adaylar = [o for o in liste if o.get("caliyor")] or liste
    if adaylar is liste:  # hiçbiri çalmıyor
        secilen = (next((o for o in liste if o["kimlik"] == _medya["son"]), None)
                   or next((o for o in liste if o.get("guncel")), liste[0]))
    else:
        secilen = (next((o for o in adaylar if o.get("guncel")), None)
                   or next((o for o in adaylar if o["kimlik"] == _medya["son"]), adaylar[0]))
    _medya["son"] = secilen["kimlik"]
    return secilen


def medya_komutu(komut):
    """Komutu seçilen oynatıcıya gönderir. Oynatıcı bulunamazsa False."""
    oturum = oturum_sec()
    if not oturum:
        return False
    return medya_sor(f"{komut}|{oturum['kimlik']}") is not None


def video_resmi(kimlik, sarki):
    """Videonun küçük resmini KAPAK_RESIMLERI'ne koyar, numarasını döndürür."""
    global _kapak_sayaci
    numara, zaman = _kapak_kayitlari.get((kimlik, sarki), (None, 0))
    if numara in KAPAK_RESIMLERI:
        return numara
    if time.time() - zaman < 5:
        return None
    _kapak_kayitlari[(kimlik, sarki)] = (None, time.time())
    cevap = medya_sor("RESIM|" + kimlik)
    if not cevap or not cevap.get("resim"):
        return None
    _kapak_sayaci += 1
    KAPAK_RESIMLERI[_kapak_sayaci] = base64.b64decode(cevap["resim"])
    while len(KAPAK_RESIMLERI) > 40:
        KAPAK_RESIMLERI.pop(next(iter(KAPAK_RESIMLERI)))
    _kapak_kayitlari[(kimlik, sarki)] = (_kapak_sayaci, time.time())
    return _kapak_sayaci


def zaman_bilgisi(oturum):
    """(kaçıncı saniyede, toplam saniye). Bilinmiyorsa (0, 0)."""
    try:
        sure, konum = float(oturum.get("sure") or 0), float(oturum.get("konum") or 0)
        gecen = float(oturum.get("gecen") or 0)
    except (TypeError, ValueError):
        return 0, 0
    if sure <= 0:
        return 0, 0
    # Oynatıcı konumu arada bir bildirir: çalıyorsa son bildirimden beri geçen süre eklenir
    if oturum.get("caliyor") and 0 < gecen <= sure:
        konum += gecen
    return round(max(0, min(konum, sure)), 1), round(sure, 1)


_albumler = {}  # (sanatçı, şarkı) -> albüm adı


def album_adi(sanatci, sarki):
    """Oynatıcı albümü söylemiyorsa internetten bulur (arka planda)."""
    anahtar = (sanatci, sarki)
    if anahtar not in _albumler:
        _albumler[anahtar] = ""

        def ara():
            try:
                veri = json_oku("https://api.deezer.com/search?" + urllib.parse.urlencode(
                    {"q": f"{sanatci.split(',')[0]} {sarki}", "limit": 10}))
                for s in veri.get("data", []):
                    if (sanatci_tutuyor(sanatci, (s.get("artist") or {}).get("name", ""))
                            and duz(s.get("title", "")) == duz(sarki)):
                        _albumler[anahtar] = (s.get("album") or {}).get("title", "")
                        return
            except (OSError, ValueError, AttributeError):
                _albumler.pop(anahtar, None)  # sonra tekrar denenir

        threading.Thread(target=ara, daemon=True).start()
    return _albumler.get(anahtar, "")


def calan_bilgisi():
    """Deck'teki kartta gösterilecek şey: video ya da şarkı."""
    oturum = oturum_sec()
    if oturum and oturum.get("sarki"):
        spotify = "spotify" in oturum["kimlik"].lower()
        konum, sure = zaman_bilgisi(oturum)
        sonuc = {"sarki": oturum["sarki"], "sanatci": oturum.get("sanatci") or "",
                 "album": oturum.get("album") or "", "caliyor": bool(oturum.get("caliyor")),
                 "konum": konum, "sure": sure, "karisik": oturum.get("karisik"),
                 "tekrar": oturum.get("tekrar") or "", "kaynak": "Spotify" if spotify else "Tarayıcı"}
        if not spotify:
            sonuc["kapak"] = video_resmi(oturum["kimlik"], sonuc["sarki"])
        elif sonuc["sanatci"]:
            sonuc["kapak"] = kapak_numarasi(sonuc["sanatci"], sonuc["sarki"])
            sonuc["album"] = sonuc["album"] or album_adi(sonuc["sanatci"], sonuc["sarki"])
        return sonuc
    sonuc = calan_sarki()
    if sonuc and sonuc["sanatci"]:
        sonuc["kapak"] = kapak_numarasi(sonuc["sanatci"], sonuc["sarki"])
        sonuc["album"] = album_adi(sonuc["sanatci"], sonuc["sarki"])
        sonuc["kaynak"] = "Spotify"
    return sonuc


def medya_ayari(ne, deger=0):
    """Sarma, karıştırma ve tekrar. Başarılıysa True."""
    oturum = oturum_sec()
    if not oturum:
        return False
    if ne == "sar":
        komut, veri = "SAR", str(float(oturum.get("bas") or 0) + deger)
    elif ne == "karistir":
        komut, veri = "KARISTIR", "0" if oturum.get("karisik") else "1"
    else:  # tekrar: kapalı -> liste -> tek şarkı -> kapalı
        komut = "TEKRAR"
        veri = {"List": "Track", "Track": "None"}.get(oturum.get("tekrar"), "List")
    cevap = medya_sor(f"{komut}|{oturum['kimlik']}|{veri}")
    return bool(cevap and cevap.get("tamam"))


# ---------------- Donanım Arşivi (Brave, 2. ekran) ----------------

class EKRAN_BILGISI(ctypes.Structure):
    _fields_ = [("cbSize", wintypes.DWORD), ("rcMonitor", wintypes.RECT),
                ("rcWork", wintypes.RECT), ("dwFlags", wintypes.DWORD)]


def ikinci_ekranda_mi(user32, pencere):
    bilgi = EKRAN_BILGISI()
    bilgi.cbSize = ctypes.sizeof(bilgi)
    user32.GetMonitorInfoW(user32.MonitorFromWindow(pencere, 2), ctypes.byref(bilgi))
    return not bilgi.dwFlags & 1  # 1 = ana ekran


def da_mi(baslik):
    kucuk = baslik.lower()
    return ("donanım arşivi" in kucuk or "donanimarsivi" in kucuk) and "youtube" not in kucuk


def brave_penceresi(user32, kernel32):
    """Önce ikinci ekrandaki Brave penceresi: (pencere, brave.exe yolu)."""
    adaylar = [a for a in pencereleri_bul(user32, kernel32, "brave.exe") if a[1].endswith("Brave")]
    if not adaylar:
        return None, None
    adaylar.sort(key=lambda a: (not ikinci_ekranda_mi(user32, a[0]), not da_mi(a[1])))
    return adaylar[0][0], adaylar[0][2]


def brave_yolu():
    for degisken in ("ProgramFiles", "ProgramFiles(x86)", "LOCALAPPDATA"):
        kok = os.environ.get(degisken)
        if kok:
            yol = os.path.join(kok, "BraveSoftware", "Brave-Browser", "Application", "brave.exe")
            if os.path.exists(yol):
                return yol
    return None


def pencereyi_odakla(user32, pencere):
    """Pencereyi öne getirir, başarılıysa True döner."""
    if user32.IsIconic(pencere):
        user32.ShowWindow(pencere, 9)
    if user32.GetForegroundWindow() != pencere:
        tus(0x12)
        user32.SetForegroundWindow(pencere)
        time.sleep(0.2)
    if user32.GetForegroundWindow() != pencere:
        user32.ShowWindow(pencere, 6)
        user32.ShowWindow(pencere, 9)
        time.sleep(0.2)
    return user32.GetForegroundWindow() == pencere


def donanim_arsivi_ac():
    user32, kernel32 = pencere_araclari()
    pencere, yol = brave_penceresi(user32, kernel32)
    if not pencere:  # Brave kapalı: aç ve penceresini bekle
        yol = brave_yolu()
        if not yol:
            raise FileNotFoundError("Brave bulunamadı")
        one_getir()
        subprocess.Popen([yol])
        for _ in range(20):
            time.sleep(0.5)
            pencere = brave_penceresi(user32, kernel32)[0]
            if pencere:
                break
        else:
            raise OSError("Brave açılamadı")
        time.sleep(1.5)  # sekmeler gelsin
    # Tuş yanlış programa (örneğin oyuna) gitmesin diye önce Brave'in önde olduğundan emin ol
    if not pencereyi_odakla(user32, pencere):
        raise OSError("Brave öne getirilemedi")
    tus_birlikte([0x11, 0x31])  # Ctrl+1: ilk sekme
    time.sleep(0.4)
    baslik = ctypes.create_unicode_buffer(512)
    user32.GetWindowTextW(pencere, baslik, 512)
    if not da_mi(baslik.value):
        subprocess.Popen([yol, DA_ADRESI])
        return "İlk sekmede yoktu, yeni sekmede açıldı"


def pencereyi_one_al(exe_adi):
    try:
        user32, kernel32 = pencere_araclari()
        for _ in range(20):  # program yeni açılıyorsa 10 saniye kadar bekle
            time.sleep(0.5)
            pencere, baslik = pencere_bul(user32, kernel32, exe_adi)
            if not pencere:
                continue
            if user32.IsIconic(pencere):
                user32.ShowWindow(pencere, 9)  # simge durumundan çıkar
            tus(0x12)
            user32.SetForegroundWindow(pencere)
            time.sleep(0.2)
            if user32.GetForegroundWindow() != pencere:
                user32.ShowWindow(pencere, 6)  # küçültüp geri açınca Windows öne getirir
                user32.ShowWindow(pencere, 9)
            if "Updater" not in baslik:
                return
    except Exception as hata:
        print(exe_adi, "öne getirilemedi:", hata)


# ---------------- Ses düzeyi (Windows ses sistemi) ----------------

class GUID(ctypes.Structure):
    _fields_ = [("veri", ctypes.c_ubyte * 16)]

    def __init__(self, metin):
        super().__init__()
        ctypes.memmove(self.veri, uuid.UUID(metin).bytes_le, 16)


def com(nesne, sira, tipler, *degerler):
    """Windows COM nesnesinin belirtilen sıradaki işlevini çağırır."""
    tablo = ctypes.cast(nesne, ctypes.POINTER(ctypes.POINTER(ctypes.c_void_p))).contents
    islev = ctypes.WINFUNCTYPE(ctypes.HRESULT, ctypes.c_void_p, *tipler)(tablo[sira])
    return islev(nesne, *degerler)


def ses_islemi(yeni=None):
    """yeni verilirse sesi ayarlar (0-100). (düzey, sessiz_mi) döndürür."""
    ole32 = ctypes.windll.ole32
    ole32.CoInitialize(None)
    sayici, cihaz, ses = ctypes.c_void_p(), ctypes.c_void_p(), ctypes.c_void_p()
    try:
        ctypes.oledll.ole32.CoCreateInstance(
            ctypes.byref(GUID("BCDE0395-E52F-467C-8E3D-C4579291692E")), None, 23,
            ctypes.byref(GUID("A95664D2-9614-4F35-A746-DE8DB63617E6")), ctypes.byref(sayici))
        # varsayılan cihaz
        com(sayici, 4, [ctypes.c_int, ctypes.c_int, ctypes.POINTER(ctypes.c_void_p)],
            0, 1, ctypes.byref(cihaz))
        com(cihaz, 3, [ctypes.POINTER(GUID), wintypes.DWORD, ctypes.c_void_p,
                       ctypes.POINTER(ctypes.c_void_p)],
            ctypes.byref(GUID("5CDF2C82-841E-4546-9722-0CF74078229A")), 23, None, ctypes.byref(ses))
        if yeni is not None:
            com(ses, 7, [ctypes.c_float, ctypes.c_void_p], yeni / 100, None)
            com(ses, 14, [wintypes.BOOL, ctypes.c_void_p], False, None)  # sessizden çıkar
        duzey, sessiz = ctypes.c_float(), wintypes.BOOL()
        com(ses, 9, [ctypes.POINTER(ctypes.c_float)], ctypes.byref(duzey))
        com(ses, 15, [ctypes.POINTER(wintypes.BOOL)], ctypes.byref(sessiz))
        return round(duzey.value * 100), bool(sessiz.value)
    finally:
        for nesne in (ses, cihaz, sayici):
            if nesne:
                com(nesne, 2, [])  # bırak
        ole32.CoUninitialize()


# ---------------- CPU / GPU ölçümleri ----------------

def sayi(metin):
    """'45,5 °C' veya '45.5 %' yazısından 45.5 sayısını alır."""
    try:
        return float(str(metin).split()[0].replace(",", "."))
    except (ValueError, IndexError):
        return None


def dugumler(dugum):
    yield dugum
    for alt in dugum.get("Children", []):
        yield from dugumler(alt)


def sec(sensorler, tur, adlar, yedek=False):
    uygun = [(ad, deger) for _, _, t, ad, deger in sensorler if t == tur]
    for istenen in adlar:
        for ad, deger in uygun:
            if ad == istenen:
                return deger
    if yedek:
        return max((d for ad, d in uygun if "Distance" not in ad), default=None)
    return None


def lhm_coz(veri):
    """Libre Hardware Monitor verisinden CPU ve GPU değerlerini çıkarır."""
    sensorler = []
    for d in dugumler(veri):
        parca = str(d.get("SensorId", "")).strip("/").split("/")  # gpu-nvidia/0/temperature/0
        deger = sayi(d.get("Value", ""))
        if len(parca) >= 4 and deger is not None:
            if parca[-2] == "temperature" and deger <= 0:
                continue
            sensorler.append((parca[0], "/".join(parca[1:-2]), parca[-2], d.get("Text", ""), deger))

    cpu = [s for s in sensorler if s[0].endswith("cpu")]
    gpu = []
    for marka in ("nvidia", "amd", "ati", "intel"):  # önce harici ekran kartı
        adaylar = [s for s in sensorler if "gpu" in s[0] and marka in s[0]]
        if adaylar:
            numaralar = [s[1] for s in adaylar]
            asil = max(numaralar, key=numaralar.count)
            gpu = [s for s in adaylar if s[1] == asil]
            break

    return {
        "cpu_yuk": sec(cpu, "load", ["CPU Total"]),
        "cpu_isi": sec(cpu, "temperature",
                       ["CPU Package", "Core (Tctl/Tdie)", "Core (Tctl)", "Core Average"], True),
        "gpu_yuk": sec(gpu, "load", ["GPU Core", "D3D 3D"]),
        "gpu_isi": sec(gpu, "temperature", ["GPU Core"], True),
    }


def lhm_oku():
    for adres in ("127.0.0.1", ip_adresi()):
        try:
            yerel = urllib.request.build_opener(urllib.request.ProxyHandler({}))  # vekil sunucu kullanma
            with yerel.open(f"http://{adres}:{LHM_PORT}/data.json", timeout=1) as cevap:
                return lhm_coz(json.load(cevap))
        except (OSError, ValueError):
            pass
    return {}


_onceki_cpu = None


def cpu_yuk_windows():
    """Libre Hardware Monitor kapalıyken CPU kullanımını Windows'tan alır."""
    global _onceki_cpu
    bos, cekirdek, kullanici = ctypes.c_ulonglong(), ctypes.c_ulonglong(), ctypes.c_ulonglong()
    ctypes.windll.kernel32.GetSystemTimes(
        ctypes.byref(bos), ctypes.byref(cekirdek), ctypes.byref(kullanici))
    simdi = (bos.value, cekirdek.value + kullanici.value)
    onceki, _onceki_cpu = _onceki_cpu, simdi
    if not onceki or simdi[1] == onceki[1]:
        return None
    return 100 * (1 - (simdi[0] - onceki[0]) / (simdi[1] - onceki[1]))


def nvidia_oku():
    """NVIDIA kartlarda ek program olmadan GPU kullanımı ve sıcaklığı."""
    try:
        cikti = subprocess.run(
            ["nvidia-smi", "--query-gpu=utilization.gpu,temperature.gpu",
             "--format=csv,noheader,nounits"],
            capture_output=True, text=True, timeout=3,
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0)).stdout
        yuk, isi = cikti.splitlines()[0].split(",")
        return float(yuk), float(isi)
    except Exception:
        return None, None


def olcumler():
    sonuc = {"cpu_yuk": None, "cpu_isi": None, "gpu_yuk": None, "gpu_isi": None}
    lhm = lhm_oku()
    sonuc.update(lhm)
    sonuc["lhm"] = bool(lhm)  # False: Libre Hardware Monitor'e ulaşılamıyor
    if sonuc["cpu_yuk"] is None:
        try:
            sonuc["cpu_yuk"] = cpu_yuk_windows()
        except Exception:
            pass
    if sonuc["gpu_yuk"] is None and sonuc["gpu_isi"] is None:
        sonuc["gpu_yuk"], sonuc["gpu_isi"] = nvidia_oku()
    try:
        sonuc["ses"], sonuc["sessiz"] = ses_islemi()
    except Exception:
        sonuc["ses"], sonuc["sessiz"] = None, False
    try:
        sonuc["calan"] = calan_bilgisi()
    except Exception:
        sonuc["calan"] = None
    sonuc["cs2"] = cs2_durumu()
    return sonuc


# ---------------- Kabloyla açma (USB) ----------------

def adb_bul():
    """Google'ın platform-tools paketindeki adb.exe'yi arar."""
    ev = os.path.expanduser("~")
    burasi = os.path.dirname(os.path.abspath(__file__))
    kokler = [burasi, os.path.join(ev, "Downloads"), os.path.join(ev, "Desktop"),
              os.path.join(ev, "OneDrive", "Desktop"), os.path.join(ev, "OneDrive", "Masaüstü"), "C:\\"]
    for kok in kokler:
        for desen in (("platform*tools*", "adb.exe"), ("platform*tools*", "platform*tools*", "adb.exe")):
            bulunan = glob.glob(os.path.join(glob.escape(kok), *desen))
            if bulunan:
                return bulunan[0]
    return shutil.which("adb")


ADB_ADRESI = "https://dl.google.com/android/repository/platform-tools-latest-windows.zip"


def zip_ac(paket, hedef):
    try:
        with zipfile.ZipFile(paket) as z:
            z.extractall(hedef)
        return True
    except (OSError, zipfile.BadZipFile):
        return False


def adb_kur():
    """platform-tools yoksa, bu dosyanın yanına kurar."""
    if adb_bul():
        return
    burasi = os.path.dirname(os.path.abspath(__file__))

    # İndirilmiş ama çıkartılmamış zip varsa onu aç
    for kok in (burasi, os.path.join(os.path.expanduser("~"), "Downloads")):
        for paket in glob.glob(os.path.join(glob.escape(kok), "platform*tools*.zip")):
            if zip_ac(paket, burasi) and adb_bul():
                print("İndirdiğin platform-tools zip dosyası açıldı.")
                return

    print()
    print("Kabloyla açmak için Google'ın küçük bir aracı gerekiyor (platform-tools).")
    print("İndirirsen Google'ın Android SDK şartlarını kabul etmiş olursun:")
    print("  https://developer.android.com/tools/releases/platform-tools")
    try:
        cevap = input("Şimdi indirilsin mi? E yazıp Enter'a bas (istemiyorsan H): ")
    except (EOFError, RuntimeError):  # penceresiz çalışırken soru sorulamaz
        return
    if cevap.strip().lower() not in ("e", "evet"):
        return
    print("İndiriliyor, biraz bekle...")
    try:
        with tempfile.TemporaryDirectory() as gecici:
            paket = os.path.join(gecici, "platform-tools.zip")
            with urllib.request.urlopen(ADB_ADRESI, timeout=60) as gelen, open(paket, "wb") as dosya:
                shutil.copyfileobj(gelen, dosya)
            if not zip_ac(paket, burasi):
                raise OSError("zip dosyası açılamadı")
        print("Kuruldu.")
    except Exception as hata:
        print("İndirilemedi:", hata)
        print("İnternetin açık olduğundan emin olup programı kapatıp tekrar aç.")


def adb_calistir(adb, *komut):
    # Çıktı dosyaya yazılır: adb arka planda açık kaldığı için boru kullanılırsa program takılır
    with tempfile.TemporaryFile() as cikti:
        sonuc = subprocess.run([adb, *komut], stdin=subprocess.DEVNULL, stdout=cikti,
                               stderr=subprocess.STDOUT, timeout=20,
                               creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        cikti.seek(0)
        return sonuc.returncode, cikti.read().decode("utf-8", "replace")


def usb_cihazlari(adb):
    """Kabloyla bağlı telefonlar: (hazır olanlar, izin bekleyenler)."""
    hazir, bekleyen = set(), set()
    for satir in adb_calistir(adb, "devices")[1].splitlines():
        parca = satir.split()
        if len(parca) != 2 or parca[0].startswith("emulator-") or ":" in parca[0]:
            continue  # öykünücüleri (BlueStacks vb.) sayma
        if parca[1] == "device":
            hazir.add(parca[0])
        elif parca[1] == "unauthorized":
            bekleyen.add(parca[0])
    return hazir, bekleyen


TELEFON_HAZIR = threading.Event()  # telefondaki sayfa "dokunabilirsin" deyince kurulur
SAYFA_BEKLEME = 20  # saniye
PERDE_KONTROL = 3
KIOSK = "de.ozerov.fully"  # Fully Kiosk Browser: kuruluysa deck dokunmadan tam ekran açılır

IZIN_UYARISI = ("Telefon dokunmaya izin vermiyor. Geliştirici seçeneklerinde "
                "'USB hata ayıklama (Güvenlik ayarları)' seçeneğini aç.")


def telefona_dokun(adb, seri, *komut):
    """Telefona tuş ya da dokunma gönderir. İzin yoksa söyler ve False döner."""
    kod, cikti = adb_calistir(adb, "-s", seri, "shell", "input", *komut)
    if "SecurityException" in cikti or "INJECT_EVENTS" in cikti:
        print(IZIN_UYARISI)
        return False
    return kod == 0


def tam_ekran_yap(adb, seri):
    if not TELEFON_HAZIR.wait(SAYFA_BEKLEME):
        return  # sayfa hazır demeden dokunulmaz, yanlışlıkla bir tuşa basılmasın
    time.sleep(0.8)
    olcu = re.findall(r"(\d+)x(\d+)", adb_calistir(adb, "-s", seri, "shell", "wm", "size")[1])
    if olcu:
        # dik de yatay da olsa ekranın içinde kalan bir nokta
        nokta = str(min(int(olcu[-1][0]), int(olcu[-1][1])) // 2)
        for deneme in range(2):
            TELEFON_HAZIR.clear()
            if not telefona_dokun(adb, seri, "tap", nokta, nokta):
                return
            if not TELEFON_HAZIR.wait(PERDE_KONTROL):  # sayfa sustuysa tam ekran olmuştur
                return
        print("Otomatik dokunma işe yaramadı, telefonda ekrana bir kez dokun.")


def telefonda_ac(adb, seri):
    """Kabloyu bağlantı yoluna çevirir, ekranı uyandırır, deck'i tam ekran açar."""
    kod, cikti = adb_calistir(adb, "-s", seri, "reverse", f"tcp:{PORT}", f"tcp:{PORT}")
    if kod != 0:
        print("Kablo bağlantısı kurulamadı:", cikti.strip())
        return False
    telefona_dokun(adb, seri, "keyevent", "224")  # ekranı aç
    adb_calistir(adb, "-s", seri, "shell", "wm", "dismiss-keyguard")  # şifresiz kilidi geç
    if "package:" in adb_calistir(adb, "-s", seri, "shell", "pm", "path", KIOSK)[1]:
        # önce adresle, olmazsa uygulamanın kendisini aç (Start URL'deki sayfa gelir)
        for ek in (["-a", "android.intent.action.VIEW", "-d", f"http://127.0.0.1:{PORT}/kiosk", "-p", KIOSK],
                   ["-n", KIOSK + "/.MainActivity"]):
            kod, cikti = adb_calistir(adb, "-s", seri, "shell", "am", "start", *ek)
            if kod == 0 and "Error" not in cikti:
                print("Telefon kabloyla bağlandı, deck Fully Kiosk'ta açıldı.")
                return True
            print("Fully Kiosk açılamadı:", cikti.strip())
    else:
        print("Telefonda Fully Kiosk bulunamadı, tarayıcı açılıyor.")
    ac = ["-s", seri, "shell", "am", "start", "-a", "android.intent.action.VIEW",
          "-d", f"http://127.0.0.1:{PORT}/usb",
          "--es", "com.android.browser.application_id", "telefon.deck"]  # aynı sekmeyi kullan
    TELEFON_HAZIR.clear()
    # Önce Chrome'da aç: bazı telefon tarayıcıları internet yokken sayfayı hiç denemiyor
    kod, cikti = adb_calistir(adb, *ac, "-p", "com.android.chrome")
    if kod != 0 or "Error" in cikti:
        kod, cikti = adb_calistir(adb, *ac)
    if kod != 0 or "Error" in cikti:
        print("Telefonda tarayıcı açılamadı:", cikti.strip())
        return False
    print("Telefon kabloyla bağlandı, deck açıldı.")
    tam_ekran_yap(adb, seri)
    return True


def usb_tur(adb, acilanlar, sorulanlar):
    hazir, bekleyen = usb_cihazlari(adb)
    if bekleyen - sorulanlar:
        print("Telefonun ekranında 'USB hata ayıklamaya izin ver' sorusuna İzin ver de.")
    sorulanlar.clear()
    sorulanlar.update(bekleyen)
    acilanlar.intersection_update(hazir)  # kablosu çekilenleri unut
    for seri in hazir - acilanlar:
        if telefonda_ac(adb, seri):
            acilanlar.add(seri)


def usb_izle():
    acilanlar, sorulanlar = set(), set()
    adb = adb_bul()
    if adb:
        print("Kablo desteği hazır.")
        try:
            if not any(usb_cihazlari(adb)):
                print("Şu an kabloda telefon görünmüyor. Takınca deck açılacak.")
        except Exception as hata:
            print("Kablo kontrolünde sorun:", hata)
    else:
        print("DİKKAT: platform-tools klasörü bulunamadı, KABLO ÇALIŞMAZ.")
        print("Kurmak için programı kapatıp aç ve indirme sorusuna E yaz.")
    while True:
        try:
            adb = adb or adb_bul()
            if adb:
                usb_tur(adb, acilanlar, sorulanlar)
        except Exception as hata:
            print("Kablo kontrolünde sorun:", hata)
            adb = None
            time.sleep(10)
        time.sleep(2)


# ---------------- Albüm kapağı ----------------
# Kapak, şarkı ve sanatçı adıyla Deezer ve Apple'ın herkese açık aramalarından bulunur.

_kapak_kayitlari = {}  # (sanatçı, şarkı) -> (kapak numarası veya None, ne zaman denendi)
KAPAK_RESIMLERI = {}   # numara -> resim
_kapak_sayaci = 0


def duz(metin):
    """Karşılaştırma için: küçük harf, aksansız, boşluksuz."""
    metin = metin.replace("İ", "i").replace("ı", "i").casefold()
    return "".join(c for c in unicodedata.normalize("NFKD", metin) if c.isalnum())


def sanatci_tutuyor(aranan, bulunan):
    """Spotify'daki sanatçılardan biri bulunan sanatçıyla aynı mı?"""
    b = duz(bulunan)
    for parca in re.split(r",|&|;|\bfeat\b\.?|\bft\b\.?| x ", aranan, flags=re.IGNORECASE):
        a = duz(parca)
        if a and b and (a == b or (min(len(a), len(b)) > 2 and (a in b or b in a))):
            return True
    return False


def json_oku(adres):
    with urllib.request.urlopen(adres, timeout=6) as cevap:
        return json.load(cevap)


def deezer_ara(sorgu):
    veri = json_oku("https://api.deezer.com/search?" + urllib.parse.urlencode({"q": sorgu, "limit": 20}))
    return [((s.get("artist") or {}).get("name", ""), s.get("title", ""),
             (s.get("album") or {}).get("cover_medium"), (s.get("artist") or {}).get("picture_medium"))
            for s in veri.get("data", [])]


def itunes_ara(sorgu, ulke):
    veri = json_oku("https://itunes.apple.com/search?" + urllib.parse.urlencode(
        {"term": sorgu, "media": "music", "entity": "song", "limit": 20, "country": ulke}))
    return [(s.get("artistName", ""), s.get("trackName", ""),
             s.get("artworkUrl100", "").replace("100x100", "300x300") or None, None)
            for s in veri.get("results", [])]


def kapak_adresi_bul(sanatci, sarki):
    # (Remastered), [Live], "- Akustik", "feat. ..." gibi ekleri at
    sade = re.sub(r"\s*[\(\[].*?[\)\]]| - .*$| feat\..*$", "", sarki, flags=re.IGNORECASE).strip() or sarki
    ilk = re.split(r",|&|;", sanatci)[0].strip()
    aranan_sarki = duz(sade)
    sanatci_resmi = None
    for ara, sorgu in ((deezer_ara, f"{ilk} {sade}"),
                       (lambda s: itunes_ara(s, "TR"), f"{ilk} {sade}"),
                       (lambda s: itunes_ara(s, "US"), f"{ilk} {sade}"),
                       (deezer_ara, sade),
                       (deezer_ara, ilk)):
        try:
            sonuclar = ara(sorgu)
        except (OSError, ValueError, AttributeError):
            continue
        sonuclar.sort(key=lambda s: duz(s[1]) != aranan_sarki)  # adı birebir tutan önce
        for bulunan_sanatci, bulunan_sarki, kapak, resim in sonuclar:
            if not sanatci_tutuyor(sanatci, bulunan_sanatci):
                continue
            sanatci_resmi = sanatci_resmi or resim
            b = duz(bulunan_sarki)
            if kapak and aranan_sarki and b and (aranan_sarki in b or b in aranan_sarki):
                return kapak
    return sanatci_resmi  # şarkı bulunamadıysa en azından sanatçının fotoğrafı


def kapak_indir(sanatci, sarki):
    global _kapak_sayaci
    try:
        adres = kapak_adresi_bul(sanatci, sarki)
        if not adres:
            return
        with urllib.request.urlopen(adres, timeout=6) as cevap:
            resim = cevap.read()
    except (OSError, ValueError):
        return  # internet yoksa kapak gösterilmez, sonra tekrar denenir
    _kapak_sayaci += 1
    KAPAK_RESIMLERI[_kapak_sayaci] = resim
    while len(KAPAK_RESIMLERI) > 40:
        KAPAK_RESIMLERI.pop(next(iter(KAPAK_RESIMLERI)))
    _kapak_kayitlari[(sanatci, sarki)] = (_kapak_sayaci, time.time())


def kapak_numarasi(sanatci, sarki):
    """Kapak hazırsa numarasını döndürür; değilse arka planda arar."""
    numara, zaman = _kapak_kayitlari.get((sanatci, sarki), (None, 0))
    if numara in KAPAK_RESIMLERI:
        return numara
    if time.time() - zaman > 60:
        _kapak_kayitlari[(sanatci, sarki)] = (None, time.time())
        threading.Thread(target=kapak_indir, args=(sanatci, sarki), daemon=True).start()
    return None


# ---------------- CS2 paneli (Valve'ın Game State Integration özelliği) ----------------

CS2_ANAHTAR = "telefondeck"
_cs2 = {"zaman": 0.0, "mac": None}


SILAH_ADLARI = {
    "ak47": "AK-47", "m4a1": "M4A4", "m4a1_silencer": "M4A1-S", "awp": "AWP", "usp_silencer": "USP-S",
    "hkp2000": "P2000", "glock": "Glock-18", "deagle": "Desert Eagle", "elite": "Dual Berettas",
    "fiveseven": "Five-SeveN", "p250": "P250", "tec9": "Tec-9", "cz75a": "CZ75-Auto", "revolver": "R8",
    "mac10": "MAC-10", "mp9": "MP9", "mp7": "MP7", "mp5sd": "MP5-SD", "ump45": "UMP-45", "p90": "P90",
    "bizon": "PP-Bizon", "famas": "FAMAS", "galilar": "Galil AR", "aug": "AUG", "sg556": "SG 553",
    "ssg08": "SSG 08", "scar20": "SCAR-20", "g3sg1": "G3SG1", "nova": "Nova", "xm1014": "XM1014",
    "mag7": "MAG-7", "sawedoff": "Sawed-Off", "m249": "M249", "negev": "Negev", "taser": "Zeus",
    "c4": "C4", "hegrenade": "El bombası", "flashbang": "Flaş", "smokegrenade": "Sis",
    "molotov": "Molotof", "incgrenade": "Yangın", "decoy": "Yem"}


def silahlari_isle(silahlar):
    """Eldeki silah, mermisi ve cepteki bombalar."""
    el = {"silah": None, "sarjor": None, "yedek": None, "doluyor": False, "bombalar": [], "c4": False}
    for s in (silahlar or {}).values():
        kod = str(s.get("name", "")).replace("weapon_", "")
        ad = "Bıçak" if s.get("type") == "Knife" else SILAH_ADLARI.get(kod, kod.upper())
        if s.get("type") == "Grenade":
            adet = s.get("ammo_reserve", 1)
            el["bombalar"].append(f"{ad} x{adet}" if adet > 1 else ad)
        if kod == "c4":
            el["c4"] = True
        if s.get("state") in ("active", "reloading"):
            el["silah"] = ad
            el["sarjor"] = s.get("ammo_clip")
            el["yedek"] = s.get("ammo_reserve") if s.get("ammo_clip") is not None else None
            el["doluyor"] = s.get("state") == "reloading"
    return el


def cs2_isle(veri):
    """CS2'nin gönderdiği bilgiden skoru ve kendi durumunu alır."""
    _cs2["zaman"] = time.time()
    harita = veri.get("map")
    if not harita:  # ana menü
        _cs2["mac"] = None
        return
    eski = _cs2["mac"] or {}
    ad = str(harita.get("name", ""))
    if eski.get("kod") != ad:
        eski = {}
    el = veri.get("round") or {}
    gecmis = harita.get("round_wins") or {}
    mac = {"kod": ad,
        "harita": ad.split("/")[-1].split("_", 1)[-1].replace("_", " ").title(),
        "ct": harita.get("team_ct", {}).get("score", 0),
        "t": harita.get("team_t", {}).get("score", 0),
        "tur": harita.get("round", 0) + (0 if harita.get("phase") == "gameover" else 1),
        "bitti": harita.get("phase") == "gameover",
        "isinma": harita.get("phase") == "warmup",
        "gecmis": [str(gecmis[n]).split("_")[0] for n in sorted(gecmis, key=int)],
        "evre": el.get("phase"),          # freezetime / live / over
        "kazanan": el.get("win_team"),
        "bomba": el.get("bomb")}          # planted / defused / exploded
    kisisel = ("takim", "oldurme", "asist", "olum", "can", "zirh", "para", "kask", "kit",
               "les", "kafa", "flas", "duman", "yanma", "silah", "sarjor", "yedek",
               "doluyor", "bombalar", "c4")
    for alan in kisisel:
        mac[alan] = eski.get(alan)
    oyuncu = veri.get("player", {})
    # Ölünce "player" izlenen kişiye geçer: sadece kendi bilgilerini al
    if oyuncu.get("steamid") and oyuncu.get("steamid") == veri.get("provider", {}).get("steamid"):
        mac["takim"] = oyuncu.get("team") or mac["takim"]
        istatistik = oyuncu.get("match_stats")
        if istatistik:
            mac["oldurme"] = istatistik.get("kills")
            mac["asist"] = istatistik.get("assists")
            mac["olum"] = istatistik.get("deaths")
        durum = oyuncu.get("state")
        if durum:
            mac.update(can=durum.get("health"), zirh=durum.get("armor"), para=durum.get("money"),
                       kask=bool(durum.get("helmet")), kit=bool(durum.get("defusekit")),
                       les=durum.get("round_kills", 0), kafa=durum.get("round_killhs", 0),
                       flas=durum.get("flashed", 0), duman=durum.get("smoked", 0),
                       yanma=durum.get("burning", 0))
        if "weapons" in oyuncu:
            mac.update(silahlari_isle(oyuncu["weapons"]))
    elif oyuncu.get("steamid") and mac["can"] is not None:  # öldün, başkasını izliyorsun
        mac.update(can=0, zirh=0, kask=False, kit=False, flas=0, duman=0, yanma=0,
                   **silahlari_isle(None))
    _cs2["mac"] = mac


def cs2_durumu():
    if time.time() - _cs2["zaman"] > 30:  # CS2 kapandı
        return None
    return _cs2["mac"]


def steam_klasorleri():
    import winreg
    with winreg.OpenKey(winreg.HKEY_CURRENT_USER, r"Software\Valve\Steam") as anahtar:
        steam = winreg.QueryValueEx(anahtar, "SteamPath")[0]
    yollar = [steam]
    try:
        with open(os.path.join(steam, "steamapps", "libraryfolders.vdf"),
                  encoding="utf-8", errors="ignore") as dosya:
            yollar += [y.replace("\\\\", "\\") for y in re.findall(r'"path"\s+"([^"]+)"', dosya.read())]
    except OSError:
        pass
    return yollar


def cs2_kur():
    """CS2'nin bilgileri deck'e göndermesi için ayar dosyasını CS2 klasörüne koyar."""
    ayar = f'''"Telefon Deck"
{{
    "uri" "http://127.0.0.1:{PORT}/cs2"
    "timeout" "5.0"
    "buffer" "0.1"
    "throttle" "0.5"
    "heartbeat" "10.0"
    "auth" {{ "token" "{CS2_ANAHTAR}" }}
    "data"
    {{
        "provider" "1"
        "map" "1"
        "player_id" "1"
        "player_match_stats" "1"
        "player_state" "1"
        "round" "1"
        "player_weapons" "1"
        "map_round_wins" "1"
    }}
}}
'''
    try:
        for kutuphane in steam_klasorleri():
            klasor = os.path.join(kutuphane, "steamapps", "common",
                                  "Counter-Strike Global Offensive", "game", "csgo", "cfg")
            if not os.path.isdir(klasor):
                continue
            yol = os.path.join(klasor, "gamestate_integration_telefondeck.cfg")
            try:
                with open(yol, encoding="utf-8") as dosya:
                    if dosya.read() == ayar:
                        print("CS2 paneli hazır.")
                        return
            except OSError:
                pass
            with open(yol, "w", encoding="utf-8") as dosya:
                dosya.write(ayar)
            print("CS2 paneli kuruldu. CS2 açıksa kapatıp tekrar aç.")
            return
        print("CS2 klasörü bulunamadı, CS2 paneli kurulmadı.")
    except (ImportError, OSError) as hata:
        print("CS2 paneli kurulamadı:", hata)


# ---------------- Bilgisayar açılınca başlatma ----------------

def otomatik_baslat():
    """Windows açılınca deck'i penceresiz (pythonw ile) başlatır."""
    pythonw = os.path.join(os.path.dirname(sys.executable), "pythonw.exe")
    try:
        if not os.path.exists(pythonw):
            raise OSError("pythonw.exe bulunamadı")
        import winreg
        with winreg.CreateKey(winreg.HKEY_CURRENT_USER,
                              r"Software\Microsoft\Windows\CurrentVersion\Run") as anahtar:
            winreg.SetValueEx(anahtar, "TelefonDeck", 0, winreg.REG_SZ,
                              f'"{pythonw}" "{os.path.abspath(__file__)}"')
        print("Otomatik başlatma açık: bilgisayar açılınca deck penceresiz çalışacak.")
        print("Kapatmak istersen: Görev Yöneticisi > Başlangıç uygulamaları > Python > Devre dışı bırak")
    except (ImportError, OSError) as hata:
        print("Otomatik başlatma ayarlanamadı:", hata)


# ---------------- Tuş görselleri ----------------
# Logolar bu bilgisayarda kurulu uygulamaların kendisinden alınır. "gorseller"
# klasörüne resim koyarsan o kullanılır: cs2.png (logo), cs2_arka.jpg (arka plan).

GORSEL_KLASORU = os.path.join(os.path.dirname(os.path.abspath(__file__)), "gorseller")
RESIM_TURLERI = {".png": "image/png", ".jpg": "image/jpeg", ".jpeg": "image/jpeg", ".webp": "image/webp"}
# tuş -> Başlat menüsündeki adı
BASLAT_ADLARI = {"lol": "league of legends", "steam": "steam", "discord": "discord", "chatgpt": "chatgpt",
                 "claude": "claude", "antigravity": "antigravity", "klip": "medal"}
SITE_ADLARI = {"youtube": "youtube.com", "donanimarsivi": "forum.donanimarsivi.com"}
GORSELLER = {}            # bulunan resimler burada saklanır
_baslat_listesi = []
_gorsel_kilidi = threading.Lock()


def kisa_ad(ad):
    """'Donanım Arşivi' -> 'donanimarsivi', 'Klip (Medal)' -> 'klip'"""
    ad = re.sub(r"\(.*?\)", "", ad).replace("ı", "i")
    ad = unicodedata.normalize("NFKD", ad.lower())
    return re.sub(r"[^a-z0-9]", "", ad)


def png_saydam(en, boy, bgra):
    """Windows simge piksellerini saydam PNG'ye çevirir."""
    rgba = bytearray(en * boy * 4)
    rgba[0::4], rgba[1::4], rgba[2::4], rgba[3::4] = bgra[2::4], bgra[1::4], bgra[0::4], bgra[3::4]
    if not any(rgba[3::4]):  # eski simgelerde saydamlık bilgisi olmuyor
        rgba[3::4] = b"\xff" * (en * boy)
    for i in range(0, len(rgba), 4):
        a = rgba[i + 3]
        if 0 < a < 255:
            for j in (i, i + 1, i + 2):
                rgba[j] = min(255, rgba[j] * 255 // a)
    satir = en * 4
    ham = b"".join(b"\0" + rgba[y * satir:(y + 1) * satir] for y in range(boy))

    def parca(tur, veri):
        return struct.pack(">I", len(veri)) + tur + veri + struct.pack(">I", zlib.crc32(tur + veri))

    return (b"\x89PNG\r\n\x1a\n" + parca(b"IHDR", struct.pack(">IIBBBBB", en, boy, 8, 6, 0, 0, 0))
            + parca(b"IDAT", zlib.compress(ham, 6)) + parca(b"IEND", b""))


def windows_simgesi(yol, boy=128):
    """Bir programın Windows'ta görünen simgesini PNG olarak döndürür."""
    class BITMAP(ctypes.Structure):
        _fields_ = [("tur", ctypes.c_long), ("en", ctypes.c_long), ("boy", ctypes.c_long),
                    ("satir", ctypes.c_long), ("duzlem", wintypes.WORD), ("bit", wintypes.WORD),
                    ("veri", ctypes.c_void_p)]

    shell32, gdi32, user32 = ctypes.WinDLL("shell32"), ctypes.WinDLL("gdi32"), ctypes.WinDLL("user32")
    ole32 = ctypes.WinDLL("ole32")
    shell32.SHCreateItemFromParsingName.argtypes = [
        wintypes.LPCWSTR, ctypes.c_void_p, ctypes.POINTER(GUID), ctypes.POINTER(ctypes.c_void_p)]
    gdi32.GetObjectW.argtypes = [wintypes.HBITMAP, ctypes.c_int, ctypes.c_void_p]
    gdi32.DeleteObject.argtypes = [wintypes.HBITMAP]
    gdi32.GetDIBits.argtypes = [wintypes.HDC, wintypes.HBITMAP, wintypes.UINT, wintypes.UINT,
                                ctypes.c_void_p, ctypes.c_void_p, wintypes.UINT]
    user32.GetDC.argtypes, user32.GetDC.restype = [wintypes.HWND], wintypes.HDC
    user32.ReleaseDC.argtypes = [wintypes.HWND, wintypes.HDC]

    ole32.CoInitialize(None)
    fabrika, resim = ctypes.c_void_p(), wintypes.HBITMAP()
    try:
        arayuz = GUID("bcc18b79-ba16-442f-80c4-8a59c30c463b")  # IShellItemImageFactory
        if shell32.SHCreateItemFromParsingName(yol, None, ctypes.byref(arayuz), ctypes.byref(fabrika)):
            return None
        com(fabrika, 3, [wintypes.SIZE, ctypes.c_int, ctypes.POINTER(wintypes.HBITMAP)],
            wintypes.SIZE(boy, boy), 0x4, ctypes.byref(resim))  # 0x4: sadece simge
        bilgi = BITMAP()
        if not gdi32.GetObjectW(resim, ctypes.sizeof(bilgi), ctypes.byref(bilgi)):
            return None
        en, yukseklik = bilgi.en, abs(bilgi.boy)
        baslik = ctypes.create_string_buffer(
            struct.pack("<IiiHHIIiiII", 40, en, -yukseklik, 1, 32, 0, 0, 0, 0, 0, 0), 1064)
        veri = ctypes.create_string_buffer(en * yukseklik * 4)
        ekran = user32.GetDC(None)
        satirlar = gdi32.GetDIBits(ekran, resim, 0, yukseklik, veri, baslik, 0)
        user32.ReleaseDC(None, ekran)
        return png_saydam(en, yukseklik, veri.raw) if satirlar == yukseklik else None
    finally:
        if resim:
            gdi32.DeleteObject(resim)
        if fabrika:
            com(fabrika, 2, [])
        ole32.CoUninitialize()


def site_simgesi(alan):
    adres = "https://www.google.com/s2/favicons?sz=128&domain=" + alan
    istek = urllib.request.Request(adres, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(istek, timeout=5) as cevap:
        return cevap.read(500_000)


def steam_resmi(oyun_no):
    """Steam'in bilgisayara indirdiği oyun görselini bulur."""
    depo = glob.escape(os.path.join(steam_klasorleri()[0], "appcache", "librarycache"))
    for ad in ("library_hero.jpg", "library_600x900.jpg", "header.jpg"):
        bulunan = (glob.glob(os.path.join(depo, f"{oyun_no}_{ad}"))
                   + glob.glob(os.path.join(depo, str(oyun_no), "**", ad), recursive=True))
        if bulunan:
            with open(bulunan[0], "rb") as dosya:
                return dosya.read()
    return None


def cs2_logosu():
    """CS2'nin yazılı logosu: önce gorseller klasörü, yoksa Steam'in indirdiği."""
    try:
        with open(os.path.join(GORSEL_KLASORU, "cs2_yazi.png"), "rb") as dosya:
            return dosya.read()
    except OSError:
        pass
    try:
        depo = glob.escape(os.path.join(steam_klasorleri()[0], "appcache", "librarycache"))
        bulunan = (glob.glob(os.path.join(depo, "730_logo.png"))
                   + glob.glob(os.path.join(depo, "730", "**", "logo.png"), recursive=True))
        if bulunan:
            with open(bulunan[0], "rb") as dosya:
                return dosya.read()
    except (ImportError, OSError, IndexError):
        pass
    return None


def simge_bul(ad):
    if ad in SITE_ADLARI:
        veri = site_simgesi(SITE_ADLARI[ad])
        return (veri, "image/jpeg" if veri[:2] == b"\xff\xd8" else "image/png")
    if ad == "cs2":
        for kutuphane in steam_klasorleri():
            exe = os.path.normpath(os.path.join(
                kutuphane, "steamapps", "common", "Counter-Strike Global Offensive",
                "game", "bin", "win64", "cs2.exe"))
            if os.path.exists(exe):
                veri = windows_simgesi(exe)
                return (veri, "image/png") if veri else None
        return None
    if ad in BASLAT_ADLARI:
        if not _baslat_listesi:
            _baslat_listesi.extend(uygulama_listesi())
        kimlik = uygulama_sec(_baslat_listesi, BASLAT_ADLARI[ad])
        veri = windows_simgesi("shell:AppsFolder\\" + kimlik) if kimlik else None
        return (veri, "image/png") if veri else None
    return None


def gorsel(no, arka=False):
    """Tuşun logosu ya da arka planı: (resim, türü). Yoksa None."""
    ad = kisa_ad(TUMU[no][0])
    dosya_adi = ad + ("_arka" if arka else "")
    for uzanti, tur in RESIM_TURLERI.items():  # önce senin koyduğun resim
        try:
            with open(os.path.join(GORSEL_KLASORU, dosya_adi + uzanti), "rb") as dosya:
                return dosya.read(), tur
        except OSError:
            pass
    with _gorsel_kilidi:
        if dosya_adi not in GORSELLER:
            try:
                if arka:
                    veri = steam_resmi(730) if ad == "cs2" else None
                    bulunan = (veri, "image/jpeg") if veri else None
                else:
                    bulunan = simge_bul(ad)
            except Exception as hata:  # görsel yoksa tuş çizim simgesiyle kalır
                print(ad, "görseli alınamadı:", hata)
                bulunan = None
            if not bulunan:
                return None
            GORSELLER[dosya_adi] = bulunan
        return GORSELLER[dosya_adi]


def gorselleri_hazirla():
    try:
        os.makedirs(GORSEL_KLASORU, exist_ok=True)
    except OSError:
        pass
    for no in range(len(TUMU)):
        gorsel(no)
        gorsel(no, True)


# ---------------- Otomatik güncelleme ----------------

def indirilenler_klasoru():
    try:
        import winreg
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER,
                            r"Software\Microsoft\Windows\CurrentVersion\Explorer\User Shell Folders") as anahtar:
            return os.path.expandvars(winreg.QueryValueEx(anahtar, "{374DE290-123F-4565-9164-39C4925E467B}")[0])
    except (ImportError, OSError):
        return os.path.join(os.path.expanduser("~"), "Downloads")


def dosya_surumu(yol):
    try:
        with open(yol, encoding="utf-8") as dosya:
            bulunan = re.search(r"^SURUM = (\d+)", dosya.read(), re.M)
    except (OSError, UnicodeError):
        return 0
    return int(bulunan.group(1)) if bulunan else 0


def yeni_surum_bul(atlanacak):
    """Bu programdan daha yeni bir telefon_deck dosyası varsa (sürüm, yol) döndürür."""
    adaylar = []
    for klasor in {indirilenler_klasoru(), os.path.dirname(os.path.abspath(__file__))}:
        for yol in glob.glob(os.path.join(glob.escape(klasor), "telefon_deck*.py")):
            surum = dosya_surumu(yol)
            if surum > SURUM and (surum, yol) not in atlanacak:
                adaylar.append((surum, yol))
    return max(adaylar, default=None)


def guncelle(yeni):
    ben = os.path.abspath(__file__)
    # önce yeni dosya açılabiliyor mu diye bakılır, bozuksa kurulmaz
    subprocess.run([sys.executable, yeni, "--kontrol"], check=True, timeout=30, capture_output=True,
                   creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    shutil.copyfile(ben, os.path.splitext(ben)[0] + "_yedek.bak")  # eski sürümün yedeği
    shutil.copyfile(yeni, ben + ".yeni")
    os.replace(ben + ".yeni", ben)
    # yeni sürüm açılınca bunu kendisi kapatır
    subprocess.Popen([sys.executable, ben, "--guncellendi"], creationflags=getattr(subprocess, "CREATE_NEW_CONSOLE", 0))


def internetten_bul(atlanacak):
    """GitHub'daki sürüm daha yeniyse bu klasöre indirir, (sürüm, yol) döndürür."""
    if not GUNCELLEME_ADRESI:
        return None
    try:
        with urllib.request.urlopen(GUNCELLEME_ADRESI, timeout=15) as gelen:
            veri = gelen.read(3_000_000)
        bulunan = re.search(r"^SURUM = (\d+)", veri.decode("utf-8"), re.M)
    except (OSError, ValueError, http.client.HTTPException):
        return None  # internet yok ya da adrese henüz dosya konmadı
    surum = int(bulunan.group(1)) if bulunan else 0
    yol = os.path.join(os.path.dirname(os.path.abspath(__file__)), "yeni_surum.py")
    if surum <= SURUM or (surum, yol) in atlanacak:
        return None
    with open(yol, "wb") as dosya:
        dosya.write(veri)
    return surum, yol


def guncelleme_izle():
    bozuk, tur = set(), 0
    while True:
        time.sleep(5)
        tur += 1
        bulunan = None
        try:
            bulunan = yeni_surum_bul(bozuk)
            if not bulunan and tur % 12 == 1:  # internete dakikada bir bakılır
                bulunan = internetten_bul(bozuk)
            if bulunan:
                print("Yeni sürüm bulundu, kuruluyor:", bulunan[1])
                guncelle(bulunan[1])
                return
        except (OSError, subprocess.SubprocessError) as hata:
            print("Güncelleme kurulamadı:", hata)
            if bulunan:
                bozuk.add(bulunan)


# ---------------- Proje notları ----------------
# Program her açılışta (güncellemeden sonra da) NOTLAR.md dosyasını yeniler.
# Programı değiştiren kişi bu metni de güncel tutmalı.

NOTLAR = """# Telefon Deck - proje notları

Ekranı kırık ama dokunmatiği çalışan telefonu (Redmi 8) Stream Deck gibi kullanma projesi.
Bilgisayarda `telefon_deck.py` çalışır, telefon tarayıcıdan bağlanır.

## Açma ve bağlanma
- `telefon_deck.py` dosyasına çift tıkla.
- Wi-Fi: pencerede yazan adresi telefona yaz (port 8765).
- Kablo: telefonda USB hata ayıklama ve 'USB hata ayıklama (Güvenlik ayarları)' açık olsun, ekran kilidi 'Yok'.
  Program telefonun ekranını açar, deck'i açar ve tam ekran yapar.
- Telefonda Fully Kiosk Browser kuruluysa deck onda açılır. Start URL: http://127.0.0.1:8765/kiosk
- Telefon Wi-Fi'den bağlanamazsa `izin_ver.bat` dosyasını bir kez çalıştır.
- Bilgisayar açılınca deck kendiliğinden başlar. Klasörü taşırsan yeni yerinden bir kez çalıştır.

## Deck'te neler var
- Uygulamalar: CS2, LoL, Steam, Discord, Donanım Arşivi (2. ekrandaki Brave), YouTube,
  ChatGPT, Claude, Antigravity, Diğer ekrana (pencereyi öbür monitöre atar)
- Alt sıra: Mikrofon (Discord), Ses aç/kapat, Ekran foto, Klip (Medal), Galeri (ekran görüntüleri telefonda)
- Müzik kartında şarkının süresi ve albümü yazar; kapağa dokununca detaylı ekran açılır (sarma, karışık, tekrar).
- Sağ taraf: saat, çalan şarkı ya da video (kapak ve oynatma tuşları), ses çubuğu, CPU/GPU ısısı ve yükü
- CS2 maçında skor ve öldürme/asist/ölüm paneli

## Gereken ayarlar
- Discord > Ayarlar > Tuş atamaları: Toggle Mute = CTRL+SHIFT+F9
- Medal klip tuşu: F8
- Isı için Libre Hardware Monitor açık olmalı: Options > Remote Web Server > Run (port 8085)

## Güncelleme
- Program dakikada bir GitHub'daki (syfox35/telefon-deck) sürüme bakar; yenisi varsa kendi kurar.
- Bu dosyayı program kendisi yazar; güncellendikçe yenilenir. Kendi notlarını ayrı bir dosyaya yaz.
- İndirilenler klasörüne sürüm numarası (SURUM) daha büyük bir `telefon_deck*.py` gelirse
  program onu kendi yerine kurar. Eski hali `telefon_deck_yedek.bak` olarak kalır.
- Kodu değiştiren kişi ya da yapay zekâ `SURUM` sayısını büyütmeli.

## Tuşları düzenleme
- Telefonda bir tuşa basılı tut: iki tuşa dokunup yerlerini değiştir, gizle ya da geri getir.
- Düzen `tus_duzeni.json` dosyasında saklanır.

## CS2 maç ekranı
- Maçtayken bütün ekran oyun göstergesi olur: skor, tur geçmişi, para, can, zırh,
  silah ve mermi, cepteki bombalar, turdaki öldürmeler, bomba uyarısı, flaş efekti.
- "Tuşlar" normal ekrana döner. Logo için `gorseller/cs2_yazi.png` konabilir.
- Ayar dosyası değişirse CS2'yi bir kez kapatıp açmak gerekir.

## Kendi görsellerin
- `gorseller` klasörüne `cs2.png` (logo) ya da `cs2_arka.jpg` (arka plan) gibi resim koy.

## Henüz denenmeyen ya da onaylanmayanlar
- Logoların Windows'tan alınması, "Diğer ekrana" tuşu, mikrofon kapalı görünümü, galeri

## Sonraya bırakılan
- Ses efekti paneli
"""


def notlari_kaydet():
    klasor = os.path.dirname(os.path.abspath(__file__))
    yol = os.path.join(klasor, "NOTLAR.md")
    try:
        try:
            with open(yol, encoding="utf-8", errors="replace") as dosya:
                eski = dosya.read()
        except FileNotFoundError:
            eski = None
        if eski == NOTLAR:
            return
        if eski is not None:  # elle yazılan bir şey varsa kaybolmasın
            shutil.copyfile(yol, os.path.join(klasor, "NOTLAR_eski.md"))
        with open(yol, "w", encoding="utf-8") as dosya:
            dosya.write(NOTLAR)
    except OSError as hata:
        print("Notlar kaydedilemedi:", hata)


def surum_yaz():
    """Hangi sürümün nereden çalıştığını yazar; güncelleme olmazsa sebebi buradan anlaşılır."""
    burasi = os.path.dirname(os.path.abspath(__file__))
    metin = (f"Çalışan sürüm: {SURUM}\nAçılış zamanı: {time.strftime('%d.%m.%Y %H:%M:%S')}\n"
             f"Çalışan dosya: {os.path.abspath(__file__)}\n"
             f"Yeni sürüm için bakılan klasörler: {indirilenler_klasoru()} | {burasi}\n")
    print(metin)
    try:
        with open(os.path.join(burasi, "telefon_deck_surum.txt"), "w", encoding="utf-8") as dosya:
            dosya.write(metin)
    except OSError as hata:
        print("Sürüm dosyası yazılamadı:", hata)


# ---------------- Sunucu ----------------

class Istek(BaseHTTPRequestHandler):
    def yanit(self, kod, metin, tur="text/plain"):
        veri = metin.encode("utf-8") if isinstance(metin, str) else metin
        self.send_response(kod)
        self.send_header("Content-Type", tur + ("; charset=utf-8" if isinstance(metin, str) else ""))
        self.send_header("Content-Length", str(len(veri)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(veri)

    def do_GET(self):
        if self.path in ("/", "/usb", "/kiosk"):
            self.yanit(200, sayfa(), "text/html")
        elif self.path.startswith("/kapak/") and self.path[7:].isdecimal() and int(self.path[7:]) in KAPAK_RESIMLERI:
            self.yanit(200, KAPAK_RESIMLERI[int(self.path[7:])], "image/jpeg")
        elif self.path.startswith(("/simge/", "/arka/")):
            tur, _, no = self.path[1:].partition("/")
            bulunan = gorsel(int(no), tur == "arka") if no.isdecimal() and int(no) < len(TUMU) else None
            if bulunan:
                self.yanit(200, *bulunan)
            else:
                self.yanit(404, "Görsel yok")
        elif self.path == "/mac":  # maçtayken sık sorulur, o yüzden küçük
            self.yanit(200, json.dumps(cs2_durumu()), "application/json")
        elif self.path == "/cs2logo":
            logo = cs2_logosu()
            if logo:
                self.yanit(200, logo, "image/png")
            else:
                self.yanit(404, "Görsel yok")
        elif self.path == "/galeri":
            self.yanit(200, json.dumps(galeri_listesi()), "application/json")
        elif self.path.startswith(("/foto/", "/kucuk/")):
            tur, _, ad = self.path[1:].partition("/")
            veri = galeri_resmi(urllib.parse.unquote(ad), tur == "kucuk")
            if veri:
                self.yanit(200, veri, "image/png")
            else:
                self.yanit(404, "Resim yok")
        elif self.path == "/durum":
            self.yanit(200, json.dumps({**olcumler(), "mikrofon_kapali": mikrofon_kapali, "surum": SURUM}), "application/json")
        else:
            self.yanit(404, "Bulunamadı")

    def cs2_al(self):
        # CS2 sadece bu bilgisayardan gönderir
        boy = self.headers.get("Content-Length", "")
        if self.client_address[0] != "127.0.0.1" or not boy.isdecimal() or int(boy) > 200_000:
            return self.yanit(403, "İzin yok")
        try:
            veri = json.loads(self.rfile.read(int(boy)))
            if veri.get("auth", {}).get("token") != CS2_ANAHTAR:
                return self.yanit(403, "İzin yok")
            cs2_isle(veri)
        except (ValueError, AttributeError, TypeError):
            return self.yanit(400, "Geçersiz veri")
        self.yanit(200, "ok")

    def do_POST(self):
        if self.path == "/cs2":
            return self.cs2_al()
        # Bu başlık, başka web sitelerinin gizlice butonlara basmasını engeller.
        if self.headers.get("X-Deck") != "1":
            return self.yanit(403, "İzin yok")
        if self.path == "/kapat" and self.client_address[0] == "127.0.0.1":
            # yeni sürüm açılırken eskisi kendini kapatır
            self.yanit(200, "kapanıyor")
            return threading.Thread(target=self.server.shutdown).start()
        if self.path == "/hazir":
            if self.client_address[0] == "127.0.0.1":  # sadece kabloyla bağlı telefon
                TELEFON_HAZIR.set()
            return self.yanit(200, "ok")
        if self.path.startswith("/medya/"):
            _, ne, *deger = self.path[1:].split("/")
            if ne not in ("sar", "karistir", "tekrar") or (ne == "sar" and not (deger and deger[0].isdecimal())):
                return self.yanit(404, "Geçersiz istek")
            try:
                if medya_ayari(ne, int(deger[0]) if ne == "sar" else 0):
                    return self.yanit(200, "ok")
                return self.yanit(409, "Bu oynatıcı bunu desteklemiyor")
            except Exception as hata:
                return self.yanit(500, f"Olmadı: {hata}")
        if self.path == "/duzen":
            boy = self.headers.get("Content-Length", "")
            if not boy.isdecimal() or int(boy) > 10_000:
                return self.yanit(400, "Geçersiz istek")
            try:
                duzen_kaydet(json.loads(self.rfile.read(int(boy))))
            except (ValueError, TypeError, OSError) as hata:
                return self.yanit(500, f"Düzen kaydedilemedi: {hata}")
            return self.yanit(200, "Kaydedildi")
        parca = self.path.strip("/").split("/")
        if len(parca) != 2 or not parca[1].isdecimal():
            return self.yanit(404, "Geçersiz istek")
        komut, no = parca[0], int(parca[1])

        if komut == "ses" and no <= 100:
            try:
                ses_islemi(no)
                return self.yanit(200, f"Ses {no}%")
            except Exception as hata:
                return self.yanit(500, f"Ses ayarlanamadı: {hata}")

        if komut == "bas" and no < len(TUMU):
            ad, hedef, _, _ = TUMU[no]
            try:
                mesaj = calistir(hedef)
                return self.yanit(200, mesaj or ad + " ✓")
            except Exception as hata:
                return self.yanit(500, f"{ad} açılamadı: {hata}")

        self.yanit(404, "Geçersiz istek")

    def log_message(self, *args):
        pass


class Sunucu(ThreadingHTTPServer):
    allow_reuse_address = False  # eski pencere açıksa uyarı versin


def ip_adresi():
    """Bilgisayarın ev ağındaki adresi. Ağ yoksa 127.0.0.1 döner, hata vermez."""
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        s.connect(("8.8.8.8", 80))  # veri gönderilmez, sadece yerel adres bulunur
        return s.getsockname()[0]
    except OSError:
        try:
            return socket.gethostbyname(socket.gethostname())
        except OSError:
            return "127.0.0.1"
    finally:
        s.close()


def sunucu_ac():
    try:
        return Sunucu(("0.0.0.0", PORT), Istek)
    except OSError:
        # arka planda eski bir deck çalışıyorsa kapanmasını iste
        istek = urllib.request.Request(f"http://127.0.0.1:{PORT}/kapat", method="POST",
                                       headers={"X-Deck": "1"})
        try:
            with urllib.request.build_opener(urllib.request.ProxyHandler({})).open(istek, timeout=3):
                pass
        except OSError:
            pass  # eskisi o anda kapanıyor olabilir, aşağıda tekrar denenir
        for deneme in range(10):
            time.sleep(1)
            try:
                return Sunucu(("0.0.0.0", PORT), Istek)
            except OSError:
                if deneme == 9:
                    raise


if __name__ == "__main__":
    if "--kontrol" in sys.argv:  # güncellemeden önce yapılan deneme açılışı
        sayfa()
        sys.exit(0)
    if sys.stdout is None:  # penceresiz çalışıyor: yazılar günlük dosyasına gitsin
        sys.stdout = sys.stderr = open(os.path.join(os.path.dirname(os.path.abspath(__file__)),
                                                    "telefon_deck_gunluk.txt"),
                                       "w", encoding="utf-8", buffering=1)
    try:
        sunucu = sunucu_ac()
        if "--guncellendi" not in sys.argv:
            adb_kur()
        print("Telefon Deck çalışıyor.")
        adres = ip_adresi()
        if adres.startswith("127."):
            print("Ağ bağlantısı yok. Telefonu kabloyla bağla.")
        else:
            print(f"Wi-Fi için telefonun tarayıcısına şunu yaz:  http://{adres}:{PORT}")
        cs2_kur()
        otomatik_baslat()
        notlari_kaydet()
        surum_yaz()
        threading.Thread(target=gorselleri_hazirla, daemon=True).start()
        print("Kapatmak için bu pencereyi kapat.")
        threading.Thread(target=usb_izle, daemon=True).start()
        threading.Thread(target=guncelleme_izle, daemon=True).start()
        sunucu.serve_forever()
        sunucu.server_close()
    except KeyboardInterrupt:
        pass
    except Exception as hata:
        print("Hata:", hata)
        print("Deck zaten açık olabilir. Açık pencereyi kapatıp tekrar dene.")
        if sys.stdin:
            input("Kapatmak için Enter'a bas...")
