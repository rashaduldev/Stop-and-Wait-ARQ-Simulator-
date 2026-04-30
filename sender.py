"""
============================================================
  Stop-and-Wait ARQ Protocol Simulator
  FILE: sender.py
  ROLE: Packet পাঠানো, ACK অপেক্ষা করা, Timeout হলে Retransmit
============================================================
"""

import socket
import time
import random

# ── Configuration ──────────────────────────────────────────
HOST             = '127.0.0.1'
PORT             = 9999
TIMEOUT          = 2.0   # সেকেন্ডে ACK-এর জন্য অপেক্ষার সময়
MAX_RETRIES      = 5     # সর্বোচ্চ কতবার re-transmit করা হবে
LOSS_PROBABILITY = 0.25  # 25% সম্ভাবনায় sender-side packet drop (simulation)
INTER_PACKET_DELAY = 0.5 # সফল delivery-র পরে পরের packet পাঠানোর আগে বিরতি (s)

# ── ANSI Color Codes ───────────────────────────────────────
GREEN  = "\033[92m"
YELLOW = "\033[93m"
RED    = "\033[91m"
CYAN   = "\033[96m"
MAGENTA= "\033[95m"
BOLD   = "\033[1m"
RESET  = "\033[0m"

DIVIDER = f"{CYAN}{'─'*55}{RESET}"


def log(tag: str, color: str, message: str):
    timestamp = time.strftime("%H:%M:%S")
    print(f"[{timestamp}] {color}{BOLD}[{tag}]{RESET} {message}")


def send_packet(sock: socket.socket,
                packet: bytes,
                seq_num: int,
                addr: tuple) -> bool:
    """
    একটি packet পাঠায় এবং ACK-এর জন্য অপেক্ষা করে।
    সফল হলে True, MAX_RETRIES শেষ হলে False ফেরত দেয়।
    """
    attempt = 0

    while attempt < MAX_RETRIES:
        attempt += 1

        # ── Sender-side Packet Loss Simulation ────────────
        if random.random() < LOSS_PROBABILITY:
            log("LOSS", RED,
                f"✗ SEQ={seq_num} | Packet ইচ্ছাকৃতভাবে DROP (attempt {attempt})")
            # Packet পাঠানো হলো না; timeout-এর মতো আচরণ করবে
        else:
            sock.sendto(packet, addr)
            log("SEND", MAGENTA,
                f"→ SEQ={seq_num} | Packet পাঠানো হলো (attempt {attempt})")

        # ── Timer শুরু ─────────────────────────────────────
        start = time.time()
        log("WAIT", YELLOW,
            f"  ACK-এর জন্য অপেক্ষা করছি (timeout={TIMEOUT}s) …")

        # ── ACK গ্রহণের চেষ্টা ────────────────────────────
        try:
            sock.settimeout(TIMEOUT)
            raw_ack, _ = sock.recvfrom(1024)
            elapsed = time.time() - start

            ack_msg = raw_ack.decode()

            # ACK parse → format: "ACK:<seq>"
            ack_seq = int(ack_msg.split(":")[1])

            if ack_seq == seq_num:
                log("ACK", GREEN,
                    f"✔ ACK পেয়েছি → SEQ={ack_seq} "
                    f"(RTT ≈ {elapsed:.3f}s)")
                return True
            else:
                log("WARN", YELLOW,
                    f"⚠ Wrong ACK: got SEQ={ack_seq}, "
                    f"expected SEQ={seq_num}. Retransmitting …")

        except socket.timeout:
            elapsed = time.time() - start
            log("TIMEOUT", RED,
                f"✗ Timeout! ({elapsed:.2f}s) ACK আসেনি → "
                f"Re-transmit করা হবে …")

    # সর্বোচ্চ retry শেষ
    log("FAIL", RED,
        f"✗ SEQ={seq_num} — {MAX_RETRIES} বার চেষ্টার পরেও delivery ব্যর্থ!")
    return False


def start_sender(data_chunks: list[str]):
    print(f"\n{DIVIDER}")
    print(f"{BOLD}{CYAN}   Stop-and-Wait ARQ — SENDER{RESET}")
    print(f"{DIVIDER}")
    print(f"  Receiver        : {HOST}:{PORT}")
    print(f"  Timeout         : {TIMEOUT}s")
    print(f"  Max Retries     : {MAX_RETRIES}")
    print(f"  Pkt Loss Prob   : {int(LOSS_PROBABILITY * 100)}%")
    print(f"  Total Packets   : {len(data_chunks)}")
    print(f"{DIVIDER}\n")

    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    receiver_addr = (HOST, PORT)

    stats = {"sent": 0, "success": 0, "failed": 0, "retransmissions": 0}
    seq_num = 0   # Stop-and-Wait: 0 এবং 1 পর্যায়ক্রমে

    try:
        for idx, chunk in enumerate(data_chunks):
            print(f"{DIVIDER}")
            log("PACKET", CYAN,
                f"Packet {idx + 1}/{len(data_chunks)} → "
                f"SEQ={seq_num} | Data='{chunk}'")

            # Packet তৈরি করা
            raw_packet = f"SEQ:{seq_num}|DATA:{chunk}".encode()
            stats["sent"] += 1

            success = send_packet(sock, raw_packet, seq_num, receiver_addr)

            if success:
                stats["success"] += 1
                seq_num = 1 - seq_num  # 0 ↔ 1 টগল
                if idx < len(data_chunks) - 1:
                    time.sleep(INTER_PACKET_DELAY)
            else:
                stats["failed"] += 1
                log("SKIP", RED,
                    f"Packet {idx + 1} skip করা হচ্ছে, পরের packet-এ যাচ্ছি।")

            print()

        # ── END সংকেত পাঠানো ──────────────────────────────
        print(f"{DIVIDER}")
        log("END", CYAN, "সব packet পাঠানো শেষ। END signal পাঠাচ্ছি …")
        sock.settimeout(TIMEOUT)
        sock.sendto(b"END", receiver_addr)
        try:
            raw, _ = sock.recvfrom(1024)
            if raw == b"END_ACK":
                log("END", GREEN, "✔ Receiver END_ACK নিশ্চিত করেছে।")
        except socket.timeout:
            log("END", YELLOW, "END_ACK আসেনি (receiver হয়তো বন্ধ)।")

    except KeyboardInterrupt:
        log("INFO", YELLOW, "Sender ম্যানুয়ালি বন্ধ করা হয়েছে।")

    finally:
        sock.close()

    # ── Final Statistics ───────────────────────────────────
    print(f"\n{DIVIDER}")
    print(f"{BOLD}{CYAN}   TRANSMISSION SUMMARY{RESET}")
    print(f"{DIVIDER}")
    print(f"  Total Packets Attempted : {stats['sent']}")
    print(f"  {GREEN}Successfully Delivered  : {stats['success']}{RESET}")
    print(f"  {RED}Failed (after retries)  : {stats['failed']}{RESET}")
    success_rate = (stats['success'] / stats['sent'] * 100) if stats['sent'] else 0
    print(f"  Delivery Rate           : {success_rate:.1f}%")
    print(f"{DIVIDER}\n")


# ── Main ───────────────────────────────────────────────────
if __name__ == "__main__":
    # পাঠানোর জন্য Data — প্রতিটি string একটি আলাদা packet হবে
    DATA = [
        "Hello, Receiver!",
        "Stop-and-Wait ARQ",
        "Packet 3: Flow Control",
        "Packet 4: Error Handling",
        "Packet 5: Timeout Demo",
        "Packet 6: Retransmission",
        "Packet 7: Almost there!",
        "Goodbye! End of stream.",
    ]

    start_sender(DATA)
