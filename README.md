## Layihə Faylları və Kod İzahı

* **`main.py`**: Kivy əsaslı Android mobil interfeysini qurur, cütlük (`BTCUSDT`, `ETHUSDT` və s.) və taymfreyim (`5m`, `15m`, `1h`, `4h`, `1d`) seçimlərini idarə edir, analiz və qrafik şəkli seçmə pəncərələrini işə salır[span_1](start_span)[span_1](end_span).
* **`analyzer.py`**: Binance API-dən şam (OHLCV) məlumatlarını çəkir, **EMA20/EMA50**, **RSI**, **MACD** və **Bollinger Bands** hesablayır, **dəstək/müqavimət** səviyyələrini tapır, **backtest** (`win-rate %`) edir və OpenCV ilə qrafik ekran görüntülərini analiz edir[span_2](start_span)[span_2](end_span).
* **`buildozer.spec`**: Layihəni Android `.apk` paketinə çevirmək üçün tətbiq adı, paket adı, Python/Kivy/OpenCV/NumPy asılılıqları və icazələri (`INTERNET`, `READ_EXTERNAL_STORAGE`, `READ_MEDIA_IMAGES`) müəyyən edir.
* **`.github/workflows/build_apk.yml`**: GitHub Actions üzərindən buludda Buildozer işə salaraq avtomatik `.apk` yığır və nəticəni `Artifacts` bölməsinə yükləyir.
