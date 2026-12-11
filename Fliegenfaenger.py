#!/usr/bin/env python3
import curses
import math
import os
import random
import subprocess
import sys
import tempfile
import time
import wave

# Speichert den Rekord zuverlässig direkt im Benutzer-Ordner (/Users/<Name>/)
HIGHSCORE_DATEI = os.path.expanduser("~/.fliegenfaenger_highscore.txt")

HOEHEN_MAP = {
    1: 18,
    2: 16,
    3: 14,
    4: 12,
    5: 10,
    6: 8,
    7: 6,
    8: 4,
    9: 2,
}

def lade_highscore():
    if os.path.exists(HIGHSCORE_DATEI):
        try:
            with open(HIGHSCORE_DATEI, "r", encoding="utf-8") as f:
                return int(f.read().strip())
        except Exception:
            return 0
    return 0

def speichere_highscore(neuer_rekord):
    try:
        with open(HIGHSCORE_DATEI, "w", encoding="utf-8") as f:
            f.write(str(neuer_rekord))
            f.flush()
            os.fsync(f.fileno())
    except Exception:
        pass

def spiele_ton(frequenz, dauer):
    samplerate = 22050
    anzahl_samples = int(samplerate * dauer)
    
    fd, pfad = tempfile.mkstemp(suffix=".wav")
    os.close(fd)
    
    with wave.open(pfad, 'w') as wav_datei:
        wav_datei.setnchannels(1)
        wav_datei.setsampwidth(1)
        wav_datei.setframerate(samplerate)
        
        daten = bytearray()
        for i in range(anzahl_samples):
            wert = 180 if math.sin(2 * math.pi * frequenz * (i / samplerate)) >= 0 else 75
            daten.append(wert)
        wav_datei.writeframes(daten)
        
    subprocess.Popen(
        f"afplay '{pfad}' && rm -f '{pfad}'",
        shell=True,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL
    )

def zeige_anleitung(stdscr, highscore):
    stdscr.nodelay(False)
    stdscr.erase()
    
    stdscr.addstr(1, 3, "=== ZX81 FLIEGENFAENGER ===")
    stdscr.addstr(3, 2, f"AKTUELLER REKORD: {highscore} PKT")
    stdscr.addstr(5, 2, "SO GEHT'S (10 RUNDEN):")
    stdscr.addstr(7, 2, "- DIE FLIEGE (*) FLIEGT IN")
    stdscr.addstr(8, 4, "9 VERSCHIEDENEN HOEHEN.")
    stdscr.addstr(10, 2, "- TASTEN [1] BIS [9]:")
    stdscr.addstr(11, 4, "1 = TIEF  ...  9 = HOCH")
    stdscr.addstr(13, 2, "- AB RUNDE 6 WIRD ES SCHNELLER!")
    stdscr.addstr(15, 2, "- PERFEKT: +20 | KNAPP: +10/+5")
    stdscr.addstr(19, 2, "[LEERTASTE] ZUM STARTEN...")
    stdscr.refresh()
    
    while True:
        taste = stdscr.getch()
        if taste == 32:
            spiele_ton(660, 0.08)
            break
            
    stdscr.nodelay(True)

def main(stdscr):
    curses.curs_set(0)
    
    hoehe, breite = stdscr.getmaxyx()
    if hoehe < 23 or breite < 32:
        stdscr.nodelay(False)
        stdscr.addstr(0, 0, f"Terminal zu klein ({breite}x{hoehe}).")
        stdscr.addstr(1, 0, "Bitte auf mindestens 32x24 vergroessern!")
        stdscr.getch()
        return

    curses.start_color()
    curses.init_pair(1, curses.COLOR_BLACK, curses.COLOR_WHITE)
    stdscr.bkgd(' ', curses.color_pair(1))

    highscore = lade_highscore()
    zeige_anleitung(stdscr, highscore)

    while True:
        stdscr.nodelay(True)
        punkte = 0

        for runde in range(1, 11):
            x = 2
            d = 1
            f = random.randint(5, 24)
            
            ziel_stufe = random.randint(1, 9)
            fliegen_y = HOEHEN_MAP[ziel_stufe]
            
            if runde <= 5:
                tempo = 0.06
            else:
                tempo = max(0.025, 0.06 - (runde - 5) * 0.007)
                
            curses.flushinp()
            gewaehlte_stufe = 1
            
            while True:
                stdscr.erase()
                
                stdscr.addstr(0, 0, f"R:{runde}/10  PKT:{punkte}  HI:{highscore}")
                
                for y_pos in HOEHEN_MAP.values():
                    stdscr.addstr(y_pos, 0, "·")
                    
                stdscr.addstr(19, f - 1, "▗ ▖")
                stdscr.addstr(20, f - 1, "(O)")
                stdscr.addstr(21, f - 2, "▟▀ ▀▙")
                
                stdscr.addstr(fliegen_y, x, "*")
                stdscr.refresh()
                
                taste = stdscr.getch()
                if ord('1') <= taste <= ord('9'):
                    gewaehlte_stufe = taste - ord('0')
                    break
                    
                x += d
                if x > 29 or x < 2:
                    d = -d
                    spiele_ton(180, 0.03)
                    
                time.sleep(tempo)

            zungen_ziel_y = HOEHEN_MAP[gewaehlte_stufe]
            for z in range(18, zungen_ziel_y - 1, -1):
                stdscr.addstr(z, f, "I")
                stdscr.refresh()
                spiele_ton(300 + (19 - z) * 40, 0.02)
                time.sleep(0.015)

            dx = abs(x - f)
            dy = abs(fliegen_y - zungen_ziel_y)
            gesamt_fehler = dx + dy

            if gesamt_fehler == 0:
                punkte += 20
                stdscr.addstr(10, 6, "VOLLTREFFER! +20")
                stdscr.refresh()
                spiele_ton(880, 0.08)
                time.sleep(0.09)
                spiele_ton(1320, 0.15)
            elif gesamt_fehler == 1:
                punkte += 10
                stdscr.addstr(10, 7, "FAST PERFEKT! +10")
                stdscr.refresh()
                spiele_ton(740, 0.15)
            elif gesamt_fehler == 2:
                punkte += 5
                stdscr.addstr(10, 7, "GESTREIFT! +5")
                stdscr.refresh()
                spiele_ton(580, 0.15)
            else:
                stdscr.addstr(10, 10, "DANEBEN!")
                stdscr.refresh()
                spiele_ton(130, 0.25)
                
            time.sleep(1.5)

        neuer_rekord = False
        if punkte > highscore:
            highscore = punkte
            speichere_highscore(highscore)
            neuer_rekord = True

        stdscr.erase()
        stdscr.addstr(7, 5, f"ENDSTAND: {punkte} PUNKTE")
        if neuer_rekord:
            stdscr.addstr(9, 5, "*** NEUER REKORD! ***")
        else:
            stdscr.addstr(9, 5, f"REKORD:   {highscore} PUNKTE")
        stdscr.addstr(13, 4, "NOCHMAL? [J] = JA / [N] = ENDE")
        stdscr.refresh()
        
        fanfare = (523, 659, 784, 1046)
        for ton in fanfare:
            spiele_ton(ton, 0.1)
            time.sleep(0.11)

        stdscr.nodelay(False)
        curses.flushinp()
        while True:
            antwort = stdscr.getch()
            if antwort in (ord('j'), ord('J')):
                spiele_ton(660, 0.08)
                break
            elif antwort in (ord('n'), ord('N')):
                spiele_ton(330, 0.1)
                time.sleep(0.12)
                return

if __name__ == "__main__":
    sys.stdout.write("\x1b[8;24;35t")
    sys.stdout.flush()
    time.sleep(0.1)
    curses.wrapper(main)
