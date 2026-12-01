import urllib.request
import json
import math
import statistics
from datetime import datetime

try:
    import cv2
    import numpy as np
    HAS_CV2 = True
except ImportError:
    HAS_CV2 = False


def fetch_binance_klines(symbol: str = "BTCUSDT", interval: str = "1h", limit: int = 200):
    """Birbaşa Binance REST API-dən şam (OHLCV) məlumatlarını çəkir (əlavə ağır kitabxana tələb etmir)."""
    clean_symbol = symbol.replace("/", "").upper().strip()
    url = f"https://api.binance.com/api/v3/klines?symbol={clean_symbol}&interval={interval}&limit={limit}"
    req = urllib.request.Request(url, headers={"User-Agent": "CryptoAnalyzerAPK/1.0"})
    with urllib.request.urlopen(req, timeout=10) as resp:
        raw = json.loads(resp.read().decode("utf-8"))

    candles = []
    for row in raw:
        candles.append({
            "timestamp": datetime.fromtimestamp(row[0] / 1000.0).strftime("%Y-%m-%d %H:%M"),
            "open": float(row[1]),
            "high": float(row[2]),
            "low": float(row[3]),
            "close": float(row[4]),
            "volume": float(row[5]),
        })
    return candles


def calc_ema(values, span):
    alpha = 2.0 / (span + 1)
    ema = [values[0]]
    for val in values[1:]:
        ema.append(alpha * val + (1 - alpha) * ema[-1])
    return ema


def calc_rsi(closes, period=14):
    if len(closes) <= period:
        return [50.0] * len(closes)
    gains = [0.0]
    losses = [0.0]
    for i in range(1, len(closes)):
        diff = closes[i] - closes[i - 1]
        gains.append(max(diff, 0.0))
        losses.append(max(-diff, 0.0))

    avg_gain = sum(gains[1:period + 1]) / period
    avg_loss = sum(losses[1:period + 1]) / period
    rsis = [50.0] * period

    for i in range(period, len(closes)):
        if i > period:
            avg_gain = (avg_gain * (period - 1) + gains[i]) / period
            avg_loss = (avg_loss * (period - 1) + losses[i]) / period
        if avg_loss == 0:
            rsis.append(100.0)
        else:
            rs = avg_gain / avg_loss
            rsis.append(100.0 - (100.0 / (1.0 + rs)))
    return rsis


def find_support_resistance(candles, window=5):
    """Lokal minimum və maksimumlara əsasən Dəstək (Support) və Müqavimət (Resistance) səviyyələrini tapır."""
    highs = [c["high"] for c in candles]
    lows = [c["low"] for c in candles]
    supports = []
    resistances = []

    for i in range(window, len(candles) - window):
        if lows[i] == min(lows[i - window:i + window + 1]):
            supports.append(lows[i])
        if highs[i] == max(highs[i - window:i + window + 1]):
            resistances.append(highs[i])

    current_price = candles[-1]["close"]
    below_supports = sorted([s for s in supports if s < current_price], reverse=True)
    above_resistances = sorted([r for r in resistances if r > current_price])

    nearest_support = below_supports[0] if below_supports else min(lows[-20:])
    nearest_resistance = above_resistances[0] if above_resistances else max(highs[-20:])
    return round(nearest_support, 6), round(nearest_resistance, 6)


def analyze_candles(candles):
    """Tam texniki analiz: EMA, RSI, MACD, Bollinger Bands, Dəstək/Müqavimət."""
    closes = [c["close"] for c in candles]
    volumes = [c["volume"] for c in candles]

    ema20 = calc_ema(closes, 20)
    ema50 = calc_ema(closes, 50)
    rsi = calc_rsi(closes, 14)

    ema12 = calc_ema(closes, 12)
    ema26 = calc_ema(closes, 26)
    macd_line = [a - b for a, b in zip(ema12, ema26)]
    signal_line = calc_ema(macd_line, 9)
    macd_hist = [m - s for m, s in zip(macd_line, signal_line)]

    sma20 = sum(closes[-20:]) / 20.0
    std20 = statistics.pstdev(closes[-20:])
    bb_upper = sma20 + 2 * std20
    bb_lower = sma20 - 2 * std20

    vol_avg20 = sum(volumes[-20:]) / 20.0
    support, resistance = find_support_resistance(candles)

    last_close = closes[-1]
    score = 0
    reasons = []

    # Trend (EMA)
    if last_close > ema20[-1] > ema50[-1]:
        score += 2
        reasons.append("Qiymət EMA20 və EMA50-dən yuxarıdadır (Güclü Qalxma Trendi).")
    elif last_close < ema20[-1] < ema50[-1]:
        score -= 2
        reasons.append("Qiymət EMA20 və EMA50-dən aşağıdadır (Güclü Düşmə Trendi).")
    else:
        reasons.append("EMA20/EMA50 qarışıqdır (Yan/Keçid zonası).")

    # RSI
    last_rsi = rsi[-1]
    if last_rsi < 30:
        score += 2
        reasons.append(f"RSI {last_rsi:.1f}: Artıq satılmış (Oversold) — sıçrayış ehtimalı.")
    elif last_rsi > 70:
        score -= 2
        reasons.append(f"RSI {last_rsi:.1f}: Artıq alınmış (Overbought) — korreksiya riski.")
    elif last_rsi >= 50:
        score += 1
        reasons.append(f"RSI {last_rsi:.1f}: 50-dən yuxarı (Müsbət momentum).")
    else:
        score -= 1
        reasons.append(f"RSI {last_rsi:.1f}: 50-dən aşağı (Zəif momentum).")

    # MACD
    if macd_line[-2] <= signal_line[-2] and macd_line[-1] > signal_line[-1]:
        score += 2
        reasons.append("MACD siqnal xəttini yuxarı kəsdi (Bullish Crossover).")
    elif macd_line[-2] >= signal_line[-2] and macd_line[-1] < signal_line[-1]:
        score -= 2
        reasons.append("MACD siqnal xəttini aşağı kəsdi (Bearish Crossover).")
    elif macd_hist[-1] > 0:
        score += 1
        reasons.append("MACD histoqramı müsbət zonadadır.")
    else:
        score -= 1
        reasons.append("MACD histoqramı mənfi zonadadır.")

    # Bollinger Bands
    if last_close <= bb_lower:
        score += 1
        reasons.append("Qiymət aşağı Bollinger zolağına toxunub (Dəstək zonası).")
    elif last_close >= bb_upper:
        score -= 1
        reasons.append("Qiymət yuxarı Bollinger zolağına toxunub (Müqavimət zonası).")

    # Həcm
    if volumes[-1] > vol_avg20 * 1.3:
        reasons.append("Həcm 20 şam ortalamasından 30%+ yüksəkdir (Güclü təsdiq).")
    else:
        reasons.append("Həcm normal səviyyədədir.")

    if score >= 3:
        verdict = "QALXMA MEYİLİ (BULLISH)"
    elif score <= -3:
        verdict = "DÜŞMƏ MEYİLİ (BEARISH)"
    else:
        verdict = "NEYTRAL / GÖZLƏMƏ ZONASI"

    return {
        "timestamp": candles[-1]["timestamp"],
        "price": last_close,
        "score": score,
        "verdict": verdict,
        "rsi": round(last_rsi, 2),
        "support": support,
        "resistance": resistance,
        "bb_upper": round(bb_upper, 6),
        "bb_lower": round(bb_lower, 6),
        "reasons": reasons,
    }


def run_backtest(candles, lookahead=5):
    """Keçmiş şamlar üzərində strategiyanın dəqiqlik (win-rate) faizini hesablayır."""
    wins = 0
    total_signals = 0
    for i in range(60, len(candles) - lookahead):
        sub = candles[:i + 1]
        res = analyze_candles(sub)
        future_close = candles[i + lookahead]["close"]
        current_close = candles[i]["close"]

        if res["score"] >= 3:
            total_signals += 1
            if future_close > current_close:
                wins += 1
        elif res["score"] <= -3:
            total_signals += 1
            if future_close < current_close:
                wins += 1

    win_rate = round((wins / total_signals) * 100, 1) if total_signals > 0 else 0.0
    return {
        "total_signals": total_signals,
        "wins": wins,
        "win_rate": win_rate,
        "lookahead": lookahead,
    }


def analyze_chart_image(image_path: str):
    """Ekran görüntüsündən (PNG/JPG) yaşıl/qırmızı şam sıxlığını və qiymət trayektoriyasını oxuyur."""
    if not HAS_CV2:
        return {"error": "OpenCV (cv2) quraşdırılmayıb."}

    img = cv2.imread(image_path)
    if img is None:
        return {"error": "Şəkil oxuna bilmədi. Düzgün fayl yolu seçin."}

    h, w, _ = img.shape
    # Qrafik mərkəz hissəsini kəs (kənar menyuları çıxar)
    crop = img[int(h * 0.1):int(h * 0.85), int(w * 0.05):int(w * 0.9)]
    hsv = cv2.cvtColor(crop, cv2.COLOR_BGR2HSV)

    # Yaşıl şamlar (Bullish)
    green_mask = cv2.inRange(hsv, (35, 50, 50), (90, 255, 255))
    # Qırmızı şamlar (Bearish)
    red_mask1 = cv2.inRange(hsv, (0, 50, 50), (10, 255, 255))
    red_mask2 = cv2.inRange(hsv, (160, 50, 50), (180, 255, 255))
    red_mask = cv2.bitwise_or(red_mask1, red_mask2)

    # Sağ tərəf (son şamlar - şəklin son 25%-i)
    ch, cw = green_mask.shape
    recent_green = int(np.sum(green_mask[:, int(cw * 0.75):] > 0))
    recent_red = int(np.sum(red_mask[:, int(cw * 0.75):] > 0))

    # Şamların şaquli mövqeyinə görə ümumi meyil (yuxarı = kiçik Y koordinatı)
    combined = cv2.bitwise_or(green_mask, red_mask)
    left_ys = np.where(combined[:, :int(cw * 0.3)] > 0)[0]
    right_ys = np.where(combined[:, int(cw * 0.7):] > 0)[0]

    slope_note = "Qiymət xətti üfüqi/yan hərəkətdədir."
    score = 0
    if len(left_ys) > 0 and len(right_ys) > 0:
        avg_left_y = float(np.mean(left_ys))
        avg_right_y = float(np.mean(right_ys))
        if avg_right_y < avg_left_y - (ch * 0.05):
            score += 2
            slope_note = "Qrafik soldan sağa yuxarı istiqamətlənib (Yüksələn trend)."
        elif avg_right_y > avg_left_y + (ch * 0.05):
            score -= 2
            slope_note = "Qrafik soldan sağa aşağı istiqamətlənib (Enən trend)."

    if recent_green > recent_red * 1.25:
        score += 1
        candle_note = "Son zonada yaşıl (alıcı) şamlar üstünlük təşkil edir."
    elif recent_red > recent_green * 1.25:
        score -= 1
        candle_note = "Son zonada qırmızı (satıcı) şamlar üstünlük təşkil edir."
    else:
        candle_note = "Son zonada alıcı və satıcı şamlar balansdadır."

    if score >= 2:
        verdict = "ŞƏKİL ANALİZİ: QALXMA MEYİLİ (BULLISH)"
    elif score <= -2:
        verdict = "ŞƏKİL ANALİZİ: DÜŞMƏ MEYİLİ (BEARISH)"
    else:
        verdict = "ŞƏKİL ANALİZİ: NEYTRAL / QƏRARSIZ"

    return {
        "verdict": verdict,
        "score": score,
        "green_pixels": recent_green,
        "red_pixels": recent_red,
        "reasons": [slope_note, candle_note],
    }
