import os
import threading
from kivy.app import App
from kivy.clock import Clock
from kivy.core.window import Window
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.button import Button
from kivy.uix.filechooser import FileChooserIconView
from kivy.uix.label import Label
from kivy.uix.popup import Popup
from kivy.uix.scrollview import ScrollView
from kivy.uix.spinner import Spinner
from kivy.uix.textinput import TextInput

from analyzer import (
    analyze_candles,
    analyze_chart_image,
    fetch_binance_klines,
    run_backtest,
)

Window.clearcolor = (0.07, 0.09, 0.13, 1)


class CryptoAnalyzerRoot(BoxLayout):
    def __init__(self, **kwargs):
        super().__init__(orientation="vertical", padding=16, spacing=12, **kwargs)

        # Başlıq
        header = Label(
            text="[b]KRİPTO QRAFİK ANALİZATORU PRO[/b]",
            markup=True,
            font_size="20sp",
            size_hint_y=None,
            height=44,
            color=(0.25, 0.85, 0.65, 1),
        )
        self.add_widget(header)

        # Cütlük və Taymfreyim seçimi
        controls = BoxLayout(size_hint_y=None, height=48, spacing=10)
        self.symbol_input = TextInput(
            text="BTCUSDT",
            hint_text="Məs: BTCUSDT, ETHUSDT",
            multiline=False,
            font_size="16sp",
            background_color=(0.14, 0.17, 0.24, 1),
            foreground_color=(1, 1, 1, 1),
            padding=[12, 12],
        )
        self.tf_spinner = Spinner(
            text="1h",
            values=("5m", "15m", "1h", "4h", "1d"),
            size_hint_x=0.4,
            font_size="16sp",
            background_color=(0.18, 0.24, 0.34, 1),
        )
        controls.add_widget(self.symbol_input)
        controls.add_widget(self.tf_spinner)
        self.add_widget(controls)

        # Düymələr paneli
        btn_row = BoxLayout(size_hint_y=None, height=50, spacing=10)
        self.btn_live = Button(
            text="Canlı Analiz + Backtest",
            font_size="15sp",
            bold=True,
            background_color=(0.12, 0.65, 0.48, 1),
        )
        self.btn_live.bind(on_release=self.start_live_analysis)

        self.btn_img = Button(
            text="Qrafik Şəkli Seç",
            font_size="15sp",
            bold=True,
            background_color=(0.22, 0.45, 0.82, 1),
        )
        self.btn_img.bind(on_release=self.open_image_picker)

        btn_row.add_widget(self.btn_live)
        btn_row.add_widget(self.btn_img)
        self.add_widget(btn_row)

        # Nəticə sahəsi (ScrollView)
        scroll = ScrollView()
        self.output_label = Label(
            text="Cütlük seçib 'Canlı Analiz + Backtest' düyməsinə basın və ya qalereyadan qrafik şəkli yükləyin.",
            markup=True,
            font_size="15sp",
            size_hint_y=None,
            halign="left",
            valign="top",
            color=(0.92, 0.94, 0.98, 1),
        )
        self.output_label.bind(
            width=lambda *x: setattr(self.output_label, "text_size", (self.output_label.width - 10, None))
        )
        self.output_label.bind(
            texture_size=lambda *x: setattr(self.output_label, "height", self.output_label.texture_size[1] + 20)
        )
        scroll.add_widget(self.output_label)
        self.add_widget(scroll)

    def set_output(self, text):
        Clock.schedule_once(lambda dt: setattr(self.output_label, "text", text), 0)

    def start_live_analysis(self, instance):
        symbol = self.symbol_input.text.strip().upper() or "BTCUSDT"
        tf = self.tf_spinner.text
        self.set_output(f"[color=#64b5f6]{symbol} ({tf}) məlumatları birjadan yüklənir...[/color]")
        threading.Thread(target=self._run_live_worker, args=(symbol, tf), daemon=True).start()

    def _run_live_worker(self, symbol, tf):
        try:
            candles = fetch_binance_klines(symbol=symbol, interval=tf, limit=200)
            res = analyze_candles(candles)
            bt = run_backtest(candles, lookahead=5)

            color = "#4caf50" if res["score"] >= 3 else ("#ef5350" if res["score"] <= -3 else "#ffb74d")
            lines = [
                f"[b]Cütlük:[/b] {symbol} | [b]Taymfreyim:[/b] {tf}",
                f"[b]Vaxt:[/b] {res['timestamp']}",
                f"[b]Cari Qiymət:[/b] {res['price']}",
                "",
                f"[b][color={color}]{res['verdict']} (Bal: {res['score']})[/color][/b]",
                "",
                f"[b]Dəstək (Support):[/b] {res['support']}",
                f"[b]Müqavimət (Resistance):[/b] {res['resistance']}",
                f"[b]Bollinger:[/b] {res['bb_lower']} — {res['bb_upper']}",
                "",
                "[b]Texniki Göstəricilər:[/b]",
            ]
            for r in res["reasons"]:
                lines.append(f"• {r}")

            lines.extend([
                "",
                "[b]Keçmiş Test (Backtest — son 200 şam):[/b]",
                f"• Siqnal sayı: {bt['total_signals']} | Dəqiq çıxan: {bt['wins']}",
                f"• Uğur faizi (Win-Rate): [b]{bt['win_rate']}%[/b] (növbəti {bt['lookahead']} şam üzrə)",
                "",
                "[i][color=#90a4ae]Qeyd: Analitik məlumatdır, maliyyə məsləhəti deyil.[/color][/i]",
            ])
            self.set_output("\n".join(lines))
        except Exception as e:
            self.set_output(f"[color=#ef5350]Xəta baş verdi:[/color] {e}")

    def open_image_picker(self, instance):
        start_path = "/sdcard" if os.path.exists("/sdcard") else os.path.expanduser("~")
        chooser = FileChooserIconView(path=start_path, filters=["*.png", "*.jpg", "*.jpeg"])
        box = BoxLayout(orientation="vertical", spacing=8)
        box.add_widget(chooser)

        btn_select = Button(text="Seçilmiş Şəkli Analiz Et", size_hint_y=None, height=48, background_color=(0.22, 0.45, 0.82, 1))
        box.add_widget(btn_select)

        popup = Popup(title="Qrafik Ekran Görüntüsünü Seçin", content=box, size_hint=(0.95, 0.9))

        def on_select(_):
            if chooser.selection:
                img_path = chooser.selection[0]
                popup.dismiss()
                self.set_output("[color=#64b5f6]Şəkil analiz edilir...[/color]")
                threading.Thread(target=self._run_image_worker, args=(img_path,), daemon=True).start()

        btn_select.bind(on_release=on_select)
        popup.open()

    def _run_image_worker(self, img_path):
        res = analyze_chart_image(img_path)
        if "error" in res:
            self.set_output(f"[color=#ef5350]{res['error']}[/color]")
            return

        color = "#4caf50" if res["score"] >= 2 else ("#ef5350" if res["score"] <= -2 else "#ffb74d")
        lines = [
            f"[b]Fayl:[/b] {os.path.basename(img_path)}",
            "",
            f"[b][color={color}]{res['verdict']} (Bal: {res['score']})[/color][/b]",
            f"• Son zonada yaşıl piksel sıxlığı: {res['green_pixels']}",
            f"• Son zonada qırmızı piksel sıxlığı: {res['red_pixels']}",
            "",
            "[b]Görüntü Təhlili:[/b]",
        ]
        for r in res["reasons"]:
            lines.append(f"• {r}")
        self.set_output("\n".join(lines))


class CryptoAnalyzerApp(App):
    def build(self):
        self.title = "Kripto Qrafik Analizatoru"
        return CryptoAnalyzerRoot()


if __name__ == "__main__":
    CryptoAnalyzerApp().run()
