"""
============================================================
  Stop-and-Wait ARQ Protocol Simulator
  FILE: receiver.py
  ROLE: Packet গ্রহণ করা এবং ACK পাঠানো
============================================================
"""

import socket
import time
import random

# ── Configuration ──────────────────────────────────────────
HOST            = '127.0.0.1'
PORT            = 9999
LOSS_PROBABILITY = 0.3   # 30% সম্ভাবনায় ACK drop হবে (loss simulation)
SIMULATED_DELAY  = 0.0   # সেকেন্ডে কৃত্রিম delay (0 = কোনো delay নেই)

# ── ANSI Color Codes (terminal output সুন্দর দেখানোর জন্য) ──
GREEN  = "\033[92m"
YELLOW = "\033[93m"
RED    = "\033[91m"
CYAN   = "\033[96m"
BOLD   = "\033[1m"
RESET  = "\033[0m"

DIVIDER = f"{CYAN}{'─'*55}{RESET}"


def log(tag: str, color: str, message: str):
    timestamp = time.strftime("%H:%M:%S")
    print(f"[{timestamp}] {color}{BOLD}[{tag}]{RESET} {message}")


def start_receiver():
    print(f"\n{DIVIDER}")
    print(f"{BOLD}{CYAN}   Stop-and-Wait ARQ — RECEIVER{RESET}")
    print(f"{DIVIDER}")
    print(f"  Host            : {HOST}:{PORT}")
    print(f"  ACK Loss Prob   : {int(LOSS_PROBABILITY * 100)}%")
    print(f"  Simulated Delay : {SIMULATED_DELAY}s")
    print(f"{DIVIDER}\n")

    # UDP Socket তৈরি
    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    sock.bind((HOST, PORT))

    log("READY", CYAN, f"Listening on {HOST}:{PORT} …")
    print()

    expected_seq = 0          # পরবর্তী কোন্ sequence number আশা করা হচ্ছে
    received_packets = []     # সফলভাবে পাওয়া সব packet

    try:
        while True:
            # ── Packet গ্রহণ ──────────────────────────────
            raw_data, sender_addr = sock.recvfrom(4096)
            message = raw_data.decode()

            # "END" সংকেত পেলে loop শেষ
            if message.strip().upper() == "END":
                log("END", YELLOW, "Sender END signal পেয়েছে। সংযোগ বন্ধ হচ্ছে।")
                sock.sendto(b"END_ACK", sender_addr)
                break

            # Packet parse করা → format: "SEQ:<num>|DATA:<payload>"
            try:
                parts   = message.split("|")
                seq_num = int(parts[0].split(":")[1])
                payload = parts[1].split(":", 1)[1]
            except (IndexError, ValueError):
                log("ERROR", RED, f"Malformed packet: {message!r}")
                continue

            print(f"{DIVIDER}")
            log("RECV", GREEN,
                f"Packet পেয়েছি → SEQ={seq_num} | Data='{payload}'")

            # ── Duplicate / Out-of-order চেক ──────────────
            if seq_num != expected_seq:
                log("DUP", YELLOW,
                    f"Duplicate/out-of-order packet (SEQ={seq_num}), "
                    f"expected SEQ={expected_seq}. পুরনো ACK পাঠাচ্ছি।")
                ack_msg = f"ACK:{seq_num}".encode()
                sock.sendto(ack_msg, sender_addr)
                continue

            # ── Packet সফলভাবে গৃহীত ──────────────────────
            received_packets.append(payload)
            log("DATA", GREEN, f"✔ Accepted  → buffer এ রাখা হলো: '{payload}'")

            # ── Simulated Delay (optional) ─────────────────
            if SIMULATED_DELAY > 0:
                log("DELAY", YELLOW,
                    f"Processing delay {SIMULATED_DELAY}s simulate হচ্ছে …")
                time.sleep(SIMULATED_DELAY)

            # ── ACK Loss Simulation ────────────────────────
            if random.random() < LOSS_PROBABILITY:
                log("LOSS", RED,
                    f"✗ ACK SEQ={seq_num} ইচ্ছাকৃতভাবে DROP করা হলো! "
                    f"(Sender timeout করবে)")
                # ACK পাঠানো হলো না — sender re-transmit করবে
            else:
                ack_msg = f"ACK:{seq_num}".encode()
                sock.sendto(ack_msg, sender_addr)
                log("ACK", CYAN, f"✔ ACK পাঠানো হলো → SEQ={seq_num}")

            expected_seq = 1 - expected_seq   # 0 ↔ 1 টগল (Stop-and-Wait)
            print()

    except KeyboardInterrupt:
        log("INFO", YELLOW, "Receiver ম্যানুয়ালি বন্ধ করা হয়েছে।")

    finally:
        sock.close()
        print(f"\n{DIVIDER}")
        log("SUMMARY", CYAN, f"মোট {len(received_packets)} টি packet সফলভাবে গৃহীত হয়েছে:")
        for i, pkt in enumerate(received_packets, 1):
            print(f"          [{i:>2}] {pkt}")
        print(f"{DIVIDER}\n")


if __name__ == "__main__":
    start_receiver()
