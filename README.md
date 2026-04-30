# Stop-and-Wait ARQ Protocol Simulator

Python + UDP Socket দিয়ে তৈরি একটি **Stop-and-Wait ARQ (Automatic Repeat reQuest)** প্রোটোকল সিমুলেটর।  
এটি **Flow Control**, **Timeout**, এবং **Packet Loss / Retransmission** real-time-এ demonstrate করে।

---

## 📁 ফাইল কাঠামো

```
stop_and_wait_arq/
├── sender.py      ← Packet পাঠায়, ACK অপেক্ষা করে, Timeout হলে Retransmit করে
├── receiver.py    ← Packet গ্রহণ করে, ACK পাঠায়, ACK Loss simulate করে
└── README.md
```

---

## ⚙️ Configuration (পরিবর্তনযোগ্য প্যারামিটার)

### `sender.py`
| Parameter | Default | বিবরণ |
|---|---|---|
| `TIMEOUT` | `2.0s` | ACK না পেলে কতক্ষণ অপেক্ষা করবে |
| `MAX_RETRIES` | `5` | সর্বোচ্চ কতবার retransmit করবে |
| `LOSS_PROBABILITY` | `0.25` | Sender-side packet drop হওয়ার সম্ভাবনা (25%) |
| `INTER_PACKET_DELAY` | `0.5s` | দুটি packet-এর মাঝে বিরতি |

### `receiver.py`
| Parameter | Default | বিবরণ |
|---|---|---|
| `LOSS_PROBABILITY` | `0.30` | ACK drop হওয়ার সম্ভাবনা (30%) |
| `SIMULATED_DELAY` | `0.0s` | Processing delay simulate করতে |

---

## 🚀 কিভাবে চালাবেন

> Python 3.x লাগবে। কোনো extra library install করতে হবে না।

**Step 1 — দুটি আলাদা Terminal খুলুন।**

**Terminal 1 (Receiver আগে চালু করুন):**
```bash
python receiver.py
```

**Terminal 2 (তারপর Sender চালু করুন):**
```bash
python sender.py
```

---

## 📊 কী দেখতে পাবেন

### Receiver Terminal
```
[14:22:01] [READY] Listening on 127.0.0.1:9999 …
[14:22:03] [RECV]  Packet পেয়েছি → SEQ=0 | Data='Hello, Receiver!'
[14:22:03] [DATA]  ✔ Accepted  → buffer-এ রাখা হলো: 'Hello, Receiver!'
[14:22:03] [LOSS]  ✗ ACK SEQ=0 ইচ্ছাকৃতভাবে DROP করা হলো!
[14:22:05] [RECV]  Packet পেয়েছি → SEQ=0 | Data='Hello, Receiver!'  ← Retransmitted
[14:22:05] [ACK]   ✔ ACK পাঠানো হলো → SEQ=0
```

### Sender Terminal
```
[14:22:03] [SEND]  → SEQ=0 | Packet পাঠানো হলো (attempt 1)
[14:22:03] [WAIT]    ACK-এর জন্য অপেক্ষা করছি (timeout=2.0s) …
[14:22:05] [TIMEOUT] ✗ Timeout! (2.00s) ACK আসেনি → Re-transmit করা হবে …
[14:22:05] [SEND]  → SEQ=0 | Packet পাঠানো হলো (attempt 2)
[14:22:05] [ACK]   ✔ ACK পেয়েছি → SEQ=0 (RTT ≈ 0.003s)
```

---

## 🔬 Protocol Flow Diagram

```
Sender                          Receiver
  |                                 |
  |── SEQ=0, Data="Hello" ─────────►|
  |                                 |── Process ──
  |◄──────────────── ACK=0 ─────────|
  |                                 |
  |── SEQ=1, Data="World" ─────────►|
  |                                 |  [ACK LOST]
  |     (Timeout! 2s)               |
  |── SEQ=1, Data="World" ─────────►| ← Retransmit
  |◄──────────────── ACK=1 ─────────|
  |                                 |
  |── END ─────────────────────────►|
  |◄──────────────── END_ACK ───────|
```

---

## 🧠 কীভাবে কাজ করে (Core Logic)

1. **Sequential Delivery** — Sender একবারে মাত্র ১টি packet পাঠায়; ACK না পাওয়া পর্যন্ত পরের packet পাঠায় না।
2. **Sequence Number Alternation** — SEQ number 0 ও 1-এর মধ্যে toggle করে। এতে duplicate packet সহজে চেনা যায়।
3. **Timeout & Retransmit** — `socket.settimeout()` দিয়ে timer set হয়। Timeout-এ একই packet আবার পাঠানো হয়।
4. **Loss Simulation** — `random.random() < LOSS_PROBABILITY` দিয়ে কৃত্রিম packet ও ACK loss তৈরি হয়।
5. **Duplicate Detection** — Receiver `expected_seq` track করে; wrong SEQ-এর packet-কে পুরনো ACK দিয়ে discard করে।

---

## 💡 পরীক্ষা-নিরীক্ষার আইডিয়া

| পরিবর্তন | প্রভাব |
|---|---|
| `LOSS_PROBABILITY = 0.0` | কোনো loss নেই, সব packet first attempt-এ যাবে |
| `LOSS_PROBABILITY = 0.8` | প্রায়ই retransmit হবে, transmission অনেক ধীর |
| `TIMEOUT = 0.5` | দ্রুত timeout, বেশি retransmit |
| `SIMULATED_DELAY = 1.5` | Receiver-এ processing slow, RTT বাড়বে |
| `MAX_RETRIES = 1` | মাত্র ১ বার retry, failure বেশি দেখা যাবে |
