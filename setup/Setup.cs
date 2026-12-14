// 뭉치 설치 프로그램 (Munchi-Setup.exe)
// build.py가 Windows에 들어 있는 C# 컴파일러로 만들어요. 펫 파일(payload.zip)과 그림이 안에 들어 있어요.
//   Munchi-Setup.exe                    설치
//   Munchi-Setup.exe --test-root DIR    시험 설치: DIR 아래에만 깔고, 자동 실행·바탕화면·앱 목록은 건드리지 않아요
//   Munchi-Setup.exe --snap DIR         화면마다 그림(PNG)으로 저장하고 끝내요 (디자인 확인용)
using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.IO;
using System.IO.Compression;
using System.Reflection;
using System.Text;
using System.Text.RegularExpressions;
using System.Threading;
using System.Windows;
using System.Windows.Controls;
using System.Windows.Controls.Primitives;
using System.Windows.Input;
using System.Windows.Media;
using System.Windows.Media.Imaging;
using System.Windows.Shapes;
using System.Windows.Threading;

[assembly: AssemblyTitle("뭉치 설치")]
[assembly: AssemblyProduct("뭉치")]

namespace Munchi
{
    public static class Program
    {
        [STAThread]
        public static int Main(string[] args)
        {
            var app = new Application();
            app.ShutdownMode = ShutdownMode.OnMainWindowClose;
            var w = new SetupWindow(args);
            if (w.SnapDir != null) { w.SnapAll(); return 0; }
            app.Run(w);
            return 0;
        }
    }

    // something you can press: mouse, Enter/Space, and UI Automation (screen readers can read and press it)
    public class Tap : Border
    {
        public Action Go;
        public string Role = "button";  // button, radio or check (what a screen reader calls it)
        public Tap()
        {
            Focusable = true; FocusVisualStyle = null; Cursor = Cursors.Hand;
            if (Background == null) Background = Brushes.Transparent;
            MouseLeftButtonUp += delegate { if (Go != null) Go(); };
            KeyDown += (s, e) => { if ((e.Key == Key.Enter || e.Key == Key.Space) && Go != null) { Go(); e.Handled = true; } };
        }
        protected override System.Windows.Automation.Peers.AutomationPeer OnCreateAutomationPeer() { return new TapPeer(this); }
    }

    public class TapPeer : System.Windows.Automation.Peers.FrameworkElementAutomationPeer, System.Windows.Automation.Provider.IInvokeProvider
    {
        public TapPeer(Tap owner) : base(owner) { }
        protected override string GetClassNameCore() { return "Tap"; }
        protected override System.Windows.Automation.Peers.AutomationControlType GetAutomationControlTypeCore()
        {
            string r = ((Tap)Owner).Role;
            return r == "radio" ? System.Windows.Automation.Peers.AutomationControlType.RadioButton
                 : r == "check" ? System.Windows.Automation.Peers.AutomationControlType.CheckBox
                 : System.Windows.Automation.Peers.AutomationControlType.Button;
        }
        public override object GetPattern(System.Windows.Automation.Peers.PatternInterface p)
        {
            return p == System.Windows.Automation.Peers.PatternInterface.Invoke ? this : base.GetPattern(p);
        }
        public void Invoke()
        {
            var t = (Tap)Owner;
            if (t.IsEnabled && t.Go != null) t.Dispatcher.BeginInvoke(t.Go);
        }
    }

    // a rounded, chunky button (keyboard: Tab to it, Enter or Space)
    public class PillButton : Tap
    {
        public event Action Click;
        Color bg, hover;
        public bool Enabled = true;
        public PillButton(string text, bool primary, double size)
        {
            bg = primary ? Ui.C("#FFC7BE") : Ui.C("#FFF6E5");
            hover = primary ? Ui.C("#FFB3A7") : Ui.C("#FBEAD0");
            Background = new SolidColorBrush(bg);
            BorderBrush = new SolidColorBrush(Ui.Brown);
            BorderThickness = new Thickness(3);
            CornerRadius = new CornerRadius(16);
            Padding = primary ? new Thickness(26, 8, 26, 9) : new Thickness(18, 7, 18, 8);
            var t = Ui.Head(text, size, Ui.Brown);
            Child = t;
            if (primary) Margin = new Thickness(0, 0, 3, 3);
            if (primary) Effect = null;
            AutomationPropertiesHelper.SetName(this, text);
            MouseEnter += delegate { if (Enabled) Background = new SolidColorBrush(hover); };
            MouseLeave += delegate { Background = new SolidColorBrush(bg); };
            Go = () => { if (Enabled && Click != null) Click(); };
            GotKeyboardFocus += delegate { BorderBrush = new SolidColorBrush(Ui.C("#E0605A")); };
            LostKeyboardFocus += delegate { BorderBrush = new SolidColorBrush(Ui.Brown); };
        }
        public void SetEnabled(bool on) { Enabled = on; Opacity = on ? 1 : 0.45; Cursor = on ? Cursors.Hand : Cursors.Arrow; }
    }

    static class AutomationPropertiesHelper
    {
        public static void SetName(DependencyObject o, string name) { System.Windows.Automation.AutomationProperties.SetName(o, name); }
    }

    static class Ui
    {
        public static Color C(string hex) { return (Color)ColorConverter.ConvertFromString(hex); }
        public static readonly Color Brown = C("#4A2A17");
        public static readonly Color Cream = C("#FFF6E5");
        public static readonly Color Sand = C("#E3C893");
        public static readonly Color Soft = C("#7A5236");
        public static readonly Color Body = C("#5C3A22");
        public static readonly Color Red = C("#E0605A");
        public static readonly FontFamily Font = new FontFamily("Malgun Gothic");
        public static SolidColorBrush B(Color c) { return new SolidColorBrush(c); }
        public static SolidColorBrush B(string hex) { return new SolidColorBrush(C(hex)); }

        public static TextBlock Head(string text, double size, Color c)
        {
            return new TextBlock { Text = text, FontFamily = Font, FontWeight = FontWeights.Bold, FontSize = size, Foreground = B(c), TextWrapping = TextWrapping.Wrap };
        }
        public static TextBlock Text(string text, double size, Color c)
        {
            return new TextBlock { Text = text, FontFamily = Font, FontSize = size, Foreground = B(c), TextWrapping = TextWrapping.Wrap, LineHeight = size * 1.5 };
        }
        // the pictures come from the pet's own skins inside payload.zip: one frame, trimmed to the pet
        static Dictionary<string, BitmapSource> cache = new Dictionary<string, BitmapSource>();
        static byte[] payload;
        public static byte[] Payload()
        {
            if (payload == null)
                using (var s = Assembly.GetExecutingAssembly().GetManifestResourceStream("payload.zip"))
                using (var m = new MemoryStream()) { s.CopyTo(m); payload = m.ToArray(); }
            return payload;
        }
        public static Stream Entry(string path)
        {
            var zip = new ZipArchive(new MemoryStream(Payload()), ZipArchiveMode.Read);
            var e = zip.GetEntry(path);
            if (e == null) return null;
            var m = new MemoryStream();
            using (var s = e.Open()) s.CopyTo(m);
            m.Position = 0;
            return m;
        }
        static readonly Dictionary<string, string> Files = new Dictionary<string, string> {
            {"bear","곰돌이.png|0"},{"bear_happy","곰돌이_happy.png|0"},{"bear_love","곰돌이_love.png|0"},
            {"bear_walk","곰돌이.png|1"},{"bear_walk2","곰돌이.png|2"},{"cat_sleep","고양이_curl.png|0"},
            {"cat","고양이.png|0"},{"rabbit","토끼.png|0"},{"frog","개구리.png|0"},{"pig","돼지.png|0"},{"penguin","펭귄.png|0"},
            {"chick","닭.png|0"},{"duck","오리.png|0"},{"donut","도넛.png|0"},{"burger","버거.png|0"},{"toast","식빵.png|0"},{"devil","데빌.png|0"} };
        public static BitmapSource Bitmap(string key)
        {
            BitmapSource bmp;
            if (cache.TryGetValue(key, out bmp)) return bmp;
            string spec;
            if (!Files.TryGetValue(key, out spec)) return null;
            var parts = spec.Split('|');
            var s = Entry("desktop/skins/" + parts[0]);
            if (s == null) return null;
            var whole = new BitmapImage();
            whole.BeginInit(); whole.CacheOption = BitmapCacheOption.OnLoad; whole.StreamSource = s; whole.EndInit();
            var src = new FormatConvertedBitmap(whole, PixelFormats.Bgra32, null, 0);
            int h = src.PixelHeight, size = h, frame = int.Parse(parts[1]);
            if ((frame + 1) * size > src.PixelWidth) frame = 0;
            var px = new byte[size * size * 4];
            src.CopyPixels(new Int32Rect(frame * size, 0, size, size), px, size * 4, 0);
            int x0 = size, y0 = size, x1 = -1, y1 = -1;
            for (int y = 0; y < size; y++)
                for (int x = 0; x < size; x++)
                    if (px[(y * size + x) * 4 + 3] > 0) { x0 = Math.Min(x0, x); x1 = Math.Max(x1, x); y0 = Math.Min(y0, y); y1 = Math.Max(y1, y); }
            if (x1 < 0) { x0 = y0 = 0; x1 = y1 = size - 1; }
            bmp = new CroppedBitmap(src, new Int32Rect(frame * size + x0, y0, x1 - x0 + 1, y1 - y0 + 1));
            bmp.Freeze();
            cache[key] = bmp;
            return bmp;
        }
        // pixel art scaled up with hard edges; height in screen pixels
        public static Image Pic(string key, double height)
        {
            var img = new Image { Source = Bitmap(key), Height = height, Stretch = Stretch.Uniform };
            RenderOptions.SetBitmapScalingMode(img, BitmapScalingMode.NearestNeighbor);
            return img;
        }
        public static Border Box(UIElement child, string bg, string border, double thick, double radius, Thickness pad)
        {
            return new Border { Child = child, Background = B(bg), BorderBrush = B(border), BorderThickness = new Thickness(thick), CornerRadius = new CornerRadius(radius), Padding = pad };
        }
        public static StackPanel Row(double gap, params UIElement[] items)
        {
            var p = new StackPanel { Orientation = Orientation.Horizontal };
            for (int i = 0; i < items.Length; i++)
            {
                var fe = items[i] as FrameworkElement;
                if (fe != null && i > 0) fe.Margin = new Thickness(gap, fe.Margin.Top, fe.Margin.Right, fe.Margin.Bottom);
                p.Children.Add(items[i]);
            }
            return p;
        }
        public static StackPanel Col(double gap, params UIElement[] items)
        {
            var p = new StackPanel { Orientation = Orientation.Vertical };
            for (int i = 0; i < items.Length; i++)
            {
                var fe = items[i] as FrameworkElement;
                if (fe != null && i > 0) fe.Margin = new Thickness(fe.Margin.Left, gap, fe.Margin.Right, fe.Margin.Bottom);
                p.Children.Add(items[i]);
            }
            return p;
        }
    }

    public class SetupWindow : Window
    {
        public string SnapDir;
        string testRoot, auto;
        string root;            // the user folder the pet goes under
        bool hasClaude, updating;

        // what they picked
        string skin = "곰돌이";
        string ai = "claude";
        string aiCustom = "";
        bool autostart = true, shortcut = true, claudeMod = true, autoUpdate = true;
        int tip;
        int page;

        // installing
        double progress, shown;
        int stepNow;
        string stepText = "";
        bool installDone, installFailed;
        bool meetNow = true, petStarted;
        string pythonw;
        readonly List<string> log = new List<string>();
        DispatcherTimer timer;
        int tick;

        Grid frame;
        ContentControl body;
        Grid footer;
        StackPanel titleRight;

        static readonly string[,] Pets = {
            {"곰돌이","bear"},{"고양이","cat"},{"토끼","rabbit"},{"개구리","frog"},{"돼지","pig"},{"펭귄","penguin"},
            {"닭","chick"},{"오리","duck"},{"도넛","donut"},{"버거","burger"},{"식빵","toast"},{"데빌","devil"} };
        static readonly string[,] Ais = {
            {"claude","Claude","C","#F7C9A0","앱 또는 웹으로"},{"chatgpt","ChatGPT","G","#C9E8C0","웹으로 열기"},
            {"gemini","Gemini","G","#C9D8F5","웹으로 열기"},{"copilot","Copilot","C","#D9CCF2","웹으로 열기"},
            {"custom","직접 고르기","+","#FFE3A8","주소·프로그램 지정"},{"none","아무것도 안 열기","…","#EDE3D3","말 걸기 칸만 열기"} };

        public SetupWindow(string[] args)
        {
            for (int i = 0; i < args.Length; i++)
            {
                if (args[i] == "--snap" && i + 1 < args.Length) SnapDir = args[++i];
                else if (args[i] == "--test-root" && i + 1 < args.Length) testRoot = args[++i];
                else if (args[i] == "--auto" && i + 1 < args.Length) auto = args[++i];  // 시험: "스킨,AI" 고르고 바로 설치
            }
            root = testRoot ?? Environment.GetFolderPath(Environment.SpecialFolder.UserProfile);
            hasClaude = DetectClaude();
            ReadExisting();

            Title = "뭉치 설치";
            Width = 720; Height = 480;
            WindowStyle = WindowStyle.None;
            AllowsTransparency = true;
            Background = Brushes.Transparent;
            ResizeMode = ResizeMode.NoResize;
            WindowStartupLocation = WindowStartupLocation.CenterScreen;
            UseLayoutRounding = true;
            TextOptions.SetTextFormattingMode(this, TextFormattingMode.Display);
            var ico = Ui.Entry("desktop/bear.ico");
            if (ico != null) Icon = BitmapFrame.Create(ico);

            Content = BuildFrame();
            ShowPage(0);
            if (auto != null && testRoot != null)
            {
                var a = auto.Split(',');
                skin = a[0]; ai = a.Length > 1 ? a[1] : "claude"; if (a.Length > 2) aiCustom = a[2];
                Loaded += delegate { StartInstall(); };
            }
            KeyDown += (s, e) => { if (e.Key == Key.Escape && page != 4) Close(); };
            Closed += delegate { StartPet(); };
        }

        bool DetectClaude()
        {
            string local = Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData);
            string claudeDir = System.IO.Path.Combine(root, ".claude");
            return Directory.Exists(System.IO.Path.Combine(local, "Packages", "Claude_pzs8sxrjxfjjc"))
                || Directory.Exists(System.IO.Path.Combine(local, "AnthropicClaude"))
                || File.Exists(System.IO.Path.Combine(claudeDir, "settings.json"))
                || Directory.Exists(System.IO.Path.Combine(claudeDir, "mods", "pixel-pet"));
        }

        // an earlier install: start from what it has
        void ReadExisting()
        {
            string f = System.IO.Path.Combine(root, ".claude", "pixel-pet", "settings.json");
            if (!File.Exists(f)) return;
            updating = true;
            try
            {
                string t = File.ReadAllText(f, Encoding.UTF8);
                var m = Regex.Match(t, "\"skin\"\\s*:\\s*\"([^\"]+)\\.png\"");
                if (m.Success) for (int i = 0; i < Pets.GetLength(0); i++) if (Pets[i, 0] == m.Groups[1].Value) skin = m.Groups[1].Value;
                m = Regex.Match(t, "\"ai\"\\s*:\\s*\"([a-z]+)\"");
                if (m.Success) ai = m.Groups[1].Value;
                m = Regex.Match(t, "\"ai_custom\"\\s*:\\s*\"((?:[^\"\\\\]|\\\\.)*)\"");
                if (m.Success) aiCustom = Regex.Unescape(m.Groups[1].Value);
                if (Regex.IsMatch(t, "\"auto_update\"\\s*:\\s*false")) autoUpdate = false;
            }
            catch (Exception) { }
        }

        // ---------- the window: title bar, page, footer ----------

        UIElement BuildFrame()
        {
            var outer = new Grid { Margin = new Thickness(4, 4, 9, 9) };
            var shadow = new Border { Background = Ui.B(Ui.Brown), CornerRadius = new CornerRadius(20), Margin = new Thickness(5, 5, -5, -5) };
            frame = new Grid();
            var card = new Border { Background = Ui.B(Ui.Cream), BorderBrush = Ui.B(Ui.Brown), BorderThickness = new Thickness(4), CornerRadius = new CornerRadius(20), Child = frame };
            outer.Children.Add(shadow);
            outer.Children.Add(card);
            frame.RowDefinitions.Add(new RowDefinition { Height = new GridLength(48) });
            frame.RowDefinitions.Add(new RowDefinition { Height = new GridLength(1, GridUnitType.Star) });
            frame.RowDefinitions.Add(new RowDefinition { Height = new GridLength(72) });

            // title bar (drag the window by it)
            var bar = new Border { Background = Ui.B("#F7C9A0"), BorderBrush = Ui.B(Ui.Brown), BorderThickness = new Thickness(0, 0, 0, 4), CornerRadius = new CornerRadius(16, 16, 0, 0) };
            var barGrid = new Grid { Margin = new Thickness(16, 0, 10, 0) };
            var left = Ui.Row(10, Ui.Pic("bear", 24), Ui.Head("뭉치 설치", 17, Ui.Brown));
            left.VerticalAlignment = VerticalAlignment.Center;
            titleRight = new StackPanel { Orientation = Orientation.Horizontal, HorizontalAlignment = HorizontalAlignment.Right, VerticalAlignment = VerticalAlignment.Center };
            barGrid.Children.Add(left);
            barGrid.Children.Add(titleRight);
            bar.Child = barGrid;
            bar.MouseLeftButtonDown += (s, e) => { try { DragMove(); } catch (InvalidOperationException) { } };
            Grid.SetRow(bar, 0);
            frame.Children.Add(bar);

            body = new ContentControl { Margin = new Thickness(28, 16, 28, 0) };
            Grid.SetRow(body, 1);
            frame.Children.Add(body);

            var dash = new Border { BorderBrush = Ui.B(Ui.Sand), BorderThickness = new Thickness(0, 3, 0, 0) };
            dash.BorderBrush = new DrawingBrush();  // replaced below by a dashed line
            var line = new Line { X1 = 0, X2 = 2000, Y1 = 1.5, Y2 = 1.5, Stroke = Ui.B(Ui.Sand), StrokeThickness = 3, StrokeDashArray = new DoubleCollection(new double[] { 3, 2 }), VerticalAlignment = VerticalAlignment.Top };
            footer = new Grid { Margin = new Thickness(24, 0, 24, 0) };
            var foot = new Grid { ClipToBounds = true };
            foot.Children.Add(line);
            foot.Children.Add(footer);
            Grid.SetRow(foot, 2);
            frame.Children.Add(foot);
            return outer;
        }

        UIElement Dots(int active)
        {
            var p = new StackPanel { Orientation = Orientation.Horizontal, VerticalAlignment = VerticalAlignment.Center };
            for (int i = 0; i < 7; i++)
            {
                p.Children.Add(new Border { Width = i == active ? 22 : 10, Height = 10, CornerRadius = new CornerRadius(5), Background = Ui.B(i == active ? Ui.Red : Ui.Sand), Margin = new Thickness(i == 0 ? 0 : 8, 0, 0, 0) });
            }
            return p;
        }

        void SetFooter(UIElement leftSide, params UIElement[] right)
        {
            footer.Children.Clear();
            if (leftSide != null)
            {
                var fe = (FrameworkElement)leftSide;
                fe.HorizontalAlignment = HorizontalAlignment.Left; fe.VerticalAlignment = VerticalAlignment.Center;
                footer.Children.Add(leftSide);
            }
            var r = Ui.Row(12, right);
            r.HorizontalAlignment = HorizontalAlignment.Right; r.VerticalAlignment = VerticalAlignment.Center;
            footer.Children.Add(r);
        }

        void SetTitleRight(bool language, bool canClose)
        {
            titleRight.Children.Clear();
            if (language)
            {
                titleRight.Children.Add(new TextBlock { Text = "언어", FontFamily = Ui.Font, FontSize = 13, Foreground = Ui.B(Ui.Brown), VerticalAlignment = VerticalAlignment.Center, Margin = new Thickness(0, 0, 8, 0) });
                var combo = new ComboBox { FontFamily = Ui.Font, FontSize = 13, Width = 120, VerticalAlignment = VerticalAlignment.Center };
                combo.Items.Add(new ComboBoxItem { Content = "한국어" });
                combo.Items.Add(new ComboBoxItem { Content = "English (곧 나와요)", IsEnabled = false });
                combo.SelectedIndex = 0;
                System.Windows.Automation.AutomationProperties.SetName(combo, "언어");
                titleRight.Children.Add(combo);
            }
            if (canClose)
            {
                var x = new PillButton("×", false, 15) { Padding = new Thickness(9, 0, 9, 2), Margin = new Thickness(10, 0, 0, 0) };
                x.CornerRadius = new CornerRadius(10); x.BorderThickness = new Thickness(2);
                System.Windows.Automation.AutomationProperties.SetName(x, "닫기");
                x.Click += Close;
                titleRight.Children.Add(x);
            }
        }

        PillButton Primary(string text, Action go) { var b = new PillButton(text, true, 17); b.Click += go; return b; }
        PillButton Secondary(string text, Action go) { var b = new PillButton(text, false, 15); b.Click += go; return b; }

        void ShowPage(int i)
        {
            page = i;
            switch (i)
            {
                case 0: PageWelcome(); break;
                case 1: PageFriend(); break;
                case 2: PageAi(); break;
                case 3: PageSettings(); break;
                case 4: PageInstalling(); break;
                case 5: PageTutorial(); break;
                case 6: PageDone(); break;
            }
        }

        // ---------- 1. hello ----------
        void PageWelcome()
        {
            SetTitleRight(true, true);
            var g = new Grid();
            g.ColumnDefinitions.Add(new ColumnDefinition { Width = new GridLength(230) });
            g.ColumnDefinitions.Add(new ColumnDefinition());
            var pet = new Grid { Width = 200, Height = 230, VerticalAlignment = VerticalAlignment.Center };
            pet.Children.Add(new Ellipse { Height = 18, Fill = Ui.B("#EBD9BC"), VerticalAlignment = VerticalAlignment.Bottom, Margin = new Thickness(18, 0, 18, 4) });
            var bear = Ui.Pic("bear_happy", 150); bear.VerticalAlignment = VerticalAlignment.Bottom; bear.Margin = new Thickness(0, 0, 0, 10);
            pet.Children.Add(bear);
            var hi = Ui.Box(Ui.Head(updating ? "또 왔네!" : "안녕!", 16, Ui.Brown), "#FFFFFF", "#4A2A17", 3, 14, new Thickness(12, 4, 12, 5));
            hi.HorizontalAlignment = HorizontalAlignment.Right; hi.VerticalAlignment = VerticalAlignment.Top;
            pet.Children.Add(hi);
            g.Children.Add(pet);
            var words = Ui.Col(14,
                Ui.Head(updating ? "새 버전으로 바꿔 줄게!" : "나는 뭉치야!", 34, Ui.Brown),
                Ui.Text(updating ? "고른 친구, 할 일, 알림은 그대로 두고\n뭉치만 새것으로 바꿔요." : "컴퓨터 화면 위를 돌아다니면서\n할 일과 알림을 챙겨 주는 작은 친구예요.", 17, Ui.Body),
                Ui.Text("버튼 몇 번이면 같이 지낼 수 있어요.\n1분이면 끝나요!", 15, Ui.Soft));
            words.VerticalAlignment = VerticalAlignment.Center; words.Margin = new Thickness(14, 0, 0, 0);
            Grid.SetColumn(words, 1);
            g.Children.Add(words);
            body.Content = g;
            var go = Primary("시작하기 →", () => ShowPage(1));
            SetFooter(Dots(0), go);
            go.Focus();
        }

        // ---------- 2. the first friend ----------
        void PageFriend()
        {
            SetTitleRight(false, true);
            var grid = new UniformGrid { Columns = 6, Rows = 2, Margin = new Thickness(0, 12, 0, 0) };
            for (int i = 0; i < Pets.GetLength(0); i++)
            {
                string name = Pets[i, 0], key = Pets[i, 1];
                bool on = name == skin;
                var pic = Ui.Pic(key, 54); pic.MaxWidth = 64; pic.VerticalAlignment = VerticalAlignment.Bottom;
                var picBox = new Grid { Height = 58 }; picBox.Children.Add(pic);
                var label = Ui.Head(name, 14, Ui.Brown); label.HorizontalAlignment = HorizontalAlignment.Center;
                string n = name;
                var cell = Card(Ui.Col(4, picBox, label), on, new Thickness(4, 6, 4, 6), name + (on ? " (골랐어요)" : ""), "radio", () => { skin = n; ShowPage(1); });
                cell.Margin = new Thickness(4); cell.MinHeight = 106;
                grid.Children.Add(cell);
            }
            body.Content = Ui.Col(4,
                Ui.Head("누구랑 먼저 지낼까요?", 25, Ui.Brown),
                Ui.Text("나중에 우클릭 → 스킨에서 언제든 바꿀 수 있어요.", 14, Ui.Soft),
                grid);
            SetFooter(Dots(1), Secondary("← 이전", () => ShowPage(0)), Primary(skin + " 좋아요 →", () => ShowPage(2)));
        }

        // ---------- 3. which AI ----------
        void PageAi()
        {
            SetTitleRight(false, true);
            var grid = new UniformGrid { Columns = 3, Rows = 2, Margin = new Thickness(-4, 10, -4, 0) };
            for (int i = 0; i < Ais.GetLength(0); i++)
            {
                string key = Ais[i, 0];
                bool on = key == ai;
                var badge = new Border { Width = 34, Height = 34, CornerRadius = new CornerRadius(12), BorderBrush = Ui.B(Ui.Brown), BorderThickness = new Thickness(2), Background = Ui.B(Ais[i, 3]), Child = new TextBlock { Text = Ais[i, 2], FontFamily = Ui.Font, FontWeight = FontWeights.Bold, FontSize = 16, Foreground = Ui.B(Ui.Brown), HorizontalAlignment = HorizontalAlignment.Center, VerticalAlignment = VerticalAlignment.Center } };
                var words = Ui.Col(2, Ui.Head(Ais[i, 1], 16, Ui.Brown), Ui.Text(Ais[i, 4], 12, Ui.Soft));
                words.VerticalAlignment = VerticalAlignment.Center;
                string k = key;
                var cell = Card(Ui.Row(10, badge, words), on, new Thickness(10, 8, 8, 8), Ais[i, 1] + (on ? " (골랐어요)" : ""), "radio", () => { ai = k; ShowPage(2); });
                cell.Margin = new Thickness(4); cell.Height = 70;
                grid.Children.Add(cell);
            }
            var col = Ui.Col(4,
                Ui.Head("뭉치를 더블클릭하면 누구를 부를까요?", 24, Ui.Brown),
                Ui.Text("평소 쓰는 AI를 골라요. 다른 AI도 우클릭 메뉴에서 열 수 있어요.", 14, Ui.Soft),
                grid);
            TextBox where = null;
            if (ai == "custom")
            {
                where = new TextBox { Text = aiCustom, FontFamily = Ui.Font, FontSize = 13, Foreground = Ui.B(Ui.Brown), BorderBrush = Ui.B(Ui.Sand), BorderThickness = new Thickness(3), Padding = new Thickness(8, 5, 8, 5), Width = 470 };
                System.Windows.Automation.AutomationProperties.SetName(where, "열 주소나 프로그램");
                where.TextChanged += delegate { aiCustom = where.Text.Trim(); };
                var label = Ui.Text("열 주소나 프로그램", 13, Ui.Brown); label.VerticalAlignment = VerticalAlignment.Center;
                var row = Ui.Row(10, label, where); row.Margin = new Thickness(0, 10, 0, 0);
                col.Children.Add(row);
                col.Children.Add(Ui.Text("예: https://… 또는 C:\\…\\프로그램.exe", 12, Ui.Soft));
            }
            body.Content = col;
            var next = Primary("다음 →", () => { if (ai == "custom" && aiCustom.Length == 0) { if (where != null) where.Focus(); return; } ShowPage(3); });
            SetFooter(Dots(2), Secondary("← 이전", () => ShowPage(1)), next);
            if (where != null) where.Focus();
        }

        // ---------- 4. a few settings ----------
        void PageSettings()
        {
            SetTitleRight(false, true);
            var opts = new List<Tuple<string, string, Func<bool>, Action<bool>>>();
            opts.Add(Tuple.Create("컴퓨터 켜면 같이 일어나기", "로그인하면 뭉치도 같이 켜져요", (Func<bool>)(() => autostart), (Action<bool>)(v => autostart = v)));
            opts.Add(Tuple.Create("바탕화면에 뭉치 아이콘", "꺼 뒀을 때 더블클릭으로 다시 불러요", (Func<bool>)(() => shortcut), (Action<bool>)(v => shortcut = v)));
            if (ai == "claude" && hasClaude)
                opts.Add(Tuple.Create("Claude 입력창에도 뭉치", "Claude 대화 칸 위에도 뭉치가 나와요", (Func<bool>)(() => claudeMod), (Action<bool>)(v => claudeMod = v)));
            opts.Add(Tuple.Create("새 버전 자동으로 받기", "새 버전이 나오면 알아서 바꿔요", (Func<bool>)(() => autoUpdate), (Action<bool>)(v => autoUpdate = v)));
            var grid = new UniformGrid { Columns = 2, Margin = new Thickness(-6, 10, -6, 0) };
            foreach (var o in opts)
            {
                var opt = o;
                bool on = opt.Item3();
                var knob = new Ellipse { Width = 16, Height = 16, Fill = Brushes.White, Stroke = Ui.B(Ui.Brown), StrokeThickness = 2, HorizontalAlignment = on ? HorizontalAlignment.Right : HorizontalAlignment.Left, Margin = new Thickness(2, 0, 2, 0) };
                var track = new Border { Width = 46, Height = 26, CornerRadius = new CornerRadius(13), BorderBrush = Ui.B(Ui.Brown), BorderThickness = new Thickness(3), Background = Ui.B(on ? "#7CC46A" : "#E3C893"), Child = knob, VerticalAlignment = VerticalAlignment.Center };
                var words = Ui.Col(3, Ui.Head(opt.Item1, 15, Ui.Brown), Ui.Text(opt.Item2, 12, Ui.Soft));
                words.VerticalAlignment = VerticalAlignment.Center; words.Width = 210;
                var cell = Card(Ui.Row(12, track, words), false, new Thickness(12, 10, 10, 10), opt.Item1 + (on ? " 켜짐" : " 꺼짐"), "check", () => { opt.Item4(!opt.Item3()); ShowPage(3); });
                cell.Margin = new Thickness(6);
                grid.Children.Add(cell);
            }
            var head = new Grid();
            head.Children.Add(Ui.Col(4, Ui.Head("몇 가지만 정해요", 25, Ui.Brown), Ui.Text("다 켜 둔 채로 넘어가도 괜찮아요.", 14, Ui.Soft)));
            var zz = Ui.Head("쿨쿨…", 14, Ui.C("#9C7A5E")); zz.Margin = new Thickness(0, 0, 4, 26); zz.VerticalAlignment = VerticalAlignment.Bottom;
            var cat = Ui.Pic("cat_sleep", 60); cat.VerticalAlignment = VerticalAlignment.Bottom;
            var sleeper = Ui.Row(2, zz, cat); sleeper.HorizontalAlignment = HorizontalAlignment.Right;
            head.Children.Add(sleeper);
            body.Content = Ui.Col(0, head, grid);
            SetFooter(Dots(3), Secondary("← 이전", () => ShowPage(2)), Primary(updating ? "바꾸기!" : "설치하기!", StartInstall));
        }

        // ---------- 5. installing ----------
        Canvas walkLane;
        Image walker;
        Border fill;
        TextBlock pct, status;
        StackPanel steps;

        static readonly string[] StepNames = { "짐 풀기", "친구들 12마리 데려오기", "집 꾸미기 (자동 실행 · 아이콘)", "Claude 입력창에 자리 만들기" };

        void PageInstalling()
        {
            SetTitleRight(false, false);
            walkLane = new Canvas { Height = 64, ClipToBounds = false };
            walker = Ui.Pic("bear_walk", 60);
            walkLane.Children.Add(walker);
            fill = new Border { Background = Ui.B("#FFC7BE"), CornerRadius = new CornerRadius(10), HorizontalAlignment = HorizontalAlignment.Left, Width = 0 };
            var bar = new Border { Height = 30, BorderBrush = Ui.B(Ui.Brown), BorderThickness = new Thickness(3), CornerRadius = new CornerRadius(15), Background = Brushes.White, Child = fill, Padding = new Thickness(2) };
            // the number sits in its own column beside the bar, so the walking bear never reaches it
            pct = Ui.Head("0%", 20, Ui.Brown);
            pct.TextAlignment = TextAlignment.Right; pct.Width = 62;
            pct.VerticalAlignment = VerticalAlignment.Bottom; pct.Margin = new Thickness(12, 0, 0, 2);
            var track = Ui.Col(4, walkLane, bar);
            var top = new Grid();
            top.ColumnDefinitions.Add(new ColumnDefinition());
            top.ColumnDefinitions.Add(new ColumnDefinition { Width = GridLength.Auto });
            Grid.SetColumn(pct, 1);
            top.Children.Add(track); top.Children.Add(pct);
            steps = new StackPanel();
            status = Ui.Text("", 13, Ui.Soft);
            body.Content = Ui.Col(10,
                Ui.Head(updating ? "뭉치를 새것으로 바꾸는 중이에요…" : "뭉치가 이사 오는 중이에요…", 25, Ui.Brown),
                top, steps);
            SetFooter(status);
            DrawSteps();
            UpdateBar();
        }

        void DrawSteps()
        {
            steps.Children.Clear();
            int count = (ai == "claude" && hasClaude && claudeMod) ? 4 : 3;
            for (int i = 0; i < count; i++)
            {
                int n = i + 1;
                bool done = installDone || stepNow > n;
                bool now = !installDone && stepNow == n;
                UIElement mark;
                if (done)
                    mark = new Border { Width = 24, Height = 24, CornerRadius = new CornerRadius(12), Background = Ui.B("#7CC46A"), BorderBrush = Ui.B(Ui.Brown), BorderThickness = new Thickness(2), Child = new TextBlock { Text = "✓", Foreground = Brushes.White, FontWeight = FontWeights.Bold, FontSize = 13, HorizontalAlignment = HorizontalAlignment.Center, VerticalAlignment = VerticalAlignment.Center } };
                else
                    mark = new Ellipse { Width = 24, Height = 24, Stroke = Ui.B(now ? Ui.Red : Ui.Sand), StrokeThickness = now ? 3 : 2, StrokeDashArray = now ? new DoubleCollection(new double[] { 1, 1 }) : null, Fill = Ui.B(Ui.Cream) };
                string label = StepNames[i];
                if (now && stepText.Length > 0 && n == 1 && stepText.Contains("Python")) label = "짐 풀기 (Python 설치 중, 1~3분)";
                var t = now ? Ui.Head(label, 15, Ui.Brown) : Ui.Text(label, 15, done ? Ui.Brown : Ui.C("#9C7A5E"));
                t.VerticalAlignment = VerticalAlignment.Center;
                var row = Ui.Row(10, mark, t); row.Margin = new Thickness(0, i == 0 ? 6 : 8, 0, 0);
                steps.Children.Add(row);
            }
        }

        void UpdateBar()
        {
            if (fill == null) return;
            double width = 600;
            var parent = fill.Parent as Border;
            if (parent != null && parent.ActualWidth > 0) width = parent.ActualWidth - 10;
            fill.Width = Math.Max(0, width * shown / 100);
            pct.Text = ((int)Math.Round(shown)) + "%";
            Canvas.SetLeft(walker, Math.Max(0, Math.Min(width - (walker.ActualWidth > 0 ? walker.ActualWidth : 58), width * shown / 100 - 30)));
            Canvas.SetTop(walker, 8 - ((tick / 4) % 2) * 3);
            walker.Source = Ui.Bitmap((tick / 4) % 2 == 0 ? "bear_walk" : "bear_walk2");
        }

        void StartInstall()
        {
            ShowPage(4);
            stepNow = 1; progress = 4;
            timer = new DispatcherTimer { Interval = TimeSpan.FromMilliseconds(50) };
            timer.Tick += delegate
            {
                tick++;
                double target = installDone ? 100 : progress;
                if (!installDone && stepNow == 1 && progress < 30) progress += 0.04;  // Python may take a while: keep walking
                if (shown < target) shown = Math.Min(target, shown + Math.Max(0.4, (target - shown) * 0.08));
                UpdateBar();
                if (installDone && shown >= 99.9)
                {
                    timer.Stop();
                    if (auto != null)
                    {
                        lock (log) File.WriteAllLines(System.IO.Path.Combine(testRoot, "setup-log.txt"), log.ToArray(), Encoding.UTF8);
                        if (!installFailed) { ShowPage(5); ShowPage(6); }
                        Close(); return;
                    }
                    if (installFailed) PageFailed(); else { ShowPage(5); }
                }
            };
            timer.Start();
            var th = new Thread(RunInstall) { IsBackground = true };
            th.Start();
        }

        static string Q(string s) { return "'" + s.Replace("'", "''") + "'"; }

        void RunInstall()
        {
            string dir = System.IO.Path.Combine(System.IO.Path.GetTempPath(), "munchi-setup-" + Guid.NewGuid().ToString("N").Substring(0, 8));
            int code = -1;
            try
            {
                Directory.CreateDirectory(dir);
                using (var zip = new ZipArchive(new MemoryStream(Ui.Payload()), ZipArchiveMode.Read))
                {
                    foreach (var e in zip.Entries)
                    {
                        string path = System.IO.Path.GetFullPath(System.IO.Path.Combine(dir, e.FullName));
                        if (!path.StartsWith(dir, StringComparison.OrdinalIgnoreCase)) continue;
                        if (e.FullName.EndsWith("/")) { Directory.CreateDirectory(path); continue; }
                        Directory.CreateDirectory(System.IO.Path.GetDirectoryName(path));
                        using (var src = e.Open()) using (var dst = File.Create(path)) src.CopyTo(dst);
                    }
                }
                var a = new StringBuilder();
                a.Append("[Console]::OutputEncoding=[Text.Encoding]::UTF8; & ").Append(Q(System.IO.Path.Combine(dir, "install.ps1")));
                a.Append(" -FromSetup -Skin ").Append(Q(skin)).Append(" -AI ").Append(Q(ai));
                if (ai == "custom") a.Append(" -AICustom ").Append(Q(aiCustom));
                if (!autostart) a.Append(" -NoAutostart");
                if (!shortcut) a.Append(" -NoShortcut");
                if (!(ai == "claude" && claudeMod)) a.Append(" -NoClaudeMod");
                if (!autoUpdate) a.Append(" -NoUpdate");
                a.Append(" -NoStart");  // the last screen starts the pet
                if (testRoot != null) a.Append(" -Root ").Append(Q(testRoot)).Append(" -NoTask");
                a.Append("; exit $LASTEXITCODE");
                var psi = new ProcessStartInfo("powershell.exe", "-NoProfile -ExecutionPolicy Bypass -Command \"" + a.ToString().Replace("\"", "\\\"") + "\"")
                {
                    UseShellExecute = false, CreateNoWindow = true, RedirectStandardOutput = true, RedirectStandardError = true,
                    StandardOutputEncoding = Encoding.UTF8, StandardErrorEncoding = Encoding.UTF8
                };
                using (var p = Process.Start(psi))
                {
                    p.ErrorDataReceived += (o, e) => { if (e.Data != null) lock (log) log.Add(e.Data); };
                    p.BeginErrorReadLine();
                    string line;
                    while ((line = p.StandardOutput.ReadLine()) != null)
                    {
                        lock (log) log.Add(line);
                        if (line.StartsWith("PYTHONW ")) pythonw = line.Substring(8).Trim();
                        var m = Regex.Match(line, "^STEP (\\d+) (.*)$");
                        if (m.Success)
                        {
                            int n = int.Parse(m.Groups[1].Value);
                            string text = m.Groups[2].Value;
                            Dispatcher.BeginInvoke((Action)(() =>
                            {
                                stepNow = n; stepText = text;
                                progress = n >= 9 ? 100 : Math.Max(progress, new double[] { 0, 12, 45, 70, 85 }[Math.Min(n, 4)]);
                                if (steps != null) DrawSteps();
                            }));
                        }
                    }
                    p.WaitForExit();
                    code = p.ExitCode;
                }
            }
            catch (Exception ex) { lock (log) log.Add(ex.Message); }
            finally { try { Directory.Delete(dir, true); } catch (Exception) { } }
            int result = code;
            Dispatcher.BeginInvoke((Action)(() =>
            {
                installFailed = result != 0;
                installedOk = result == 0;
                installDone = true; progress = 100;
                if (steps != null) DrawSteps();
            }));
        }

        void PageFailed()
        {
            SetTitleRight(false, true);
            string tail;
            lock (log)
            {
                var last = new List<string>();
                for (int i = Math.Max(0, log.Count - 6); i < log.Count; i++) if (!log[i].StartsWith("STEP ")) last.Add(log[i].Trim());
                tail = string.Join("\n", last);
            }
            var cry = Ui.Pic("bear", 90);
            var words = Ui.Col(8,
                Ui.Head("앗, 설치하다가 멈췄어요", 25, Ui.Brown),
                Ui.Text("인터넷 연결을 확인하고 한 번 더 해 볼까요?\n계속 안 되면 아래 내용을 알려 주세요.", 15, Ui.Body),
                Ui.Box(Ui.Text(tail.Length > 0 ? tail : "(알 수 없는 문제)", 12, Ui.Soft), "#FFFFFF", "#E3C893", 3, 12, new Thickness(10, 6, 10, 6)));
            words.Margin = new Thickness(18, 0, 0, 0);
            body.Content = Ui.Row(0, cry, words);
            installDone = installFailed = false; shown = progress = 0; stepNow = 0;
            SetFooter(null, Secondary("닫기", Close), Primary("다시 해 보기", StartInstall));
        }

        // ---------- 6. how to play ----------
        static readonly string[][] Tips = {
            new[] { "Ctrl|Alt|Space", "말 걸기", "뭐 할까?", "bear_happy", "세 키를 같이 누르면 뭉치 옆에 작은 입력칸이 열려요. 하고 싶은 말을 쓰고 Enter!", "간식|타이머 25분|3시에 회의|친구 토끼" },
            new[] { "?", "뭐라고 할지 모르겠으면", "다 알려 줄게!", "bear", "입력칸에 물음표만 쓰면 할 수 있는 말이 종류별로 나와요. 눌러서 바로 써 볼 수도 있어요.", "" },
            new[] { "마우스 오른쪽 클릭", "메뉴 열기", "메뉴 짠!", "bear_love", "뭉치를 오른쪽 클릭하면 친구 부르기, 스킨 바꾸기, 옷장, 집중 타이머가 다 모여 있어요.", "" },
            new[] { "더블클릭", "고른 AI 열기", "불러올게!", "bear_happy", "뭉치를 두 번 톡톡 누르면 아까 고른 AI가 열려요. 마우스로 잡아서 옮길 수도 있어요.", "" },
        };

        void PageTutorial()
        {
            SetTitleRight(false, true);
            var t = Tips[tip];
            if (tip == 3 && ai == "none") t = new[] { "더블클릭", "말 걸기 칸 열기", "부르셨어요?", "bear_happy", "뭉치를 두 번 톡톡 누르면 말 걸기 칸이 열려요. 마우스로 잡아서 옮길 수도 있어요.", "" };
            var head = new Grid();
            head.Children.Add(Ui.Head("뭉치랑 노는 법", 25, Ui.Brown));
            var count = Ui.Head("이것만 알면 돼요 · " + (tip + 1) + " / 4", 14, Ui.Soft); count.HorizontalAlignment = HorizontalAlignment.Right; count.VerticalAlignment = VerticalAlignment.Bottom;
            head.Children.Add(count);

            var pet = new Grid { Width = 140, Height = 180 };
            pet.Children.Add(new Ellipse { Height = 14, Fill = Ui.B("#F1E6D2"), VerticalAlignment = VerticalAlignment.Bottom, Margin = new Thickness(14, 0, 14, 2) });
            var img = Ui.Pic(t[3], 110); img.VerticalAlignment = VerticalAlignment.Bottom; img.Margin = new Thickness(0, 0, 0, 8);
            pet.Children.Add(img);
            var say = Ui.Box(Ui.Head(t[2], 13, Ui.Brown), "#FFF6E5", "#4A2A17", 3, 14, new Thickness(10, 3, 10, 4));
            say.HorizontalAlignment = HorizontalAlignment.Center; say.VerticalAlignment = VerticalAlignment.Top;
            pet.Children.Add(say);

            var keys = new WrapPanel();
            string[] ks = t[0].Split('|');
            for (int i = 0; i < ks.Length; i++)
            {
                if (i > 0) keys.Children.Add(new TextBlock { Text = "+", FontFamily = Ui.Font, FontWeight = FontWeights.Bold, FontSize = 18, Foreground = Ui.B("#9C7A5E"), Margin = new Thickness(6, 4, 6, 0) });
                var cap = new Grid { Margin = new Thickness(0, 0, 0, 4) };
                cap.Children.Add(new Border { Background = Ui.B(Ui.Brown), CornerRadius = new CornerRadius(10), Margin = new Thickness(0, 4, 0, -4) });
                cap.Children.Add(Ui.Box(Ui.Head(ks[i], 17, Ui.Brown), "#FFF6E5", "#4A2A17", 3, 10, new Thickness(12, 4, 12, 5)));
                keys.Children.Add(cap);
            }
            var right = Ui.Col(10, keys, Ui.Head(t[1], 21, Ui.Brown), Ui.Text(t[4], 14, Ui.Body));
            if (t[5].Length > 0)
            {
                var chips = new WrapPanel();
                foreach (var c in t[5].Split('|'))
                    chips.Children.Add(Ui.Box(Ui.Text(c, 13, Ui.Brown), "#FFE3DD", "#F0B3A8", 2, 999, new Thickness(10, 1, 10, 2)));
                foreach (FrameworkElement c in chips.Children) c.Margin = new Thickness(0, 0, 6, 0);
                right.Children.Add(chips);
                chips.Margin = new Thickness(0, 10, 0, 0);
            }
            right.VerticalAlignment = VerticalAlignment.Center; right.Width = 400; right.Margin = new Thickness(20, 0, 0, 0);
            var card = Ui.Box(Ui.Row(0, pet, right), "#FFFFFF", "#E3C893", 3, 20, new Thickness(18, 12, 18, 12));
            card.Margin = new Thickness(0, 12, 0, 0);
            body.Content = Ui.Col(0, head, card);

            var skipText = new TextBlock { Text = "건너뛰기", FontFamily = Ui.Font, FontSize = 13, Foreground = Ui.B(Ui.Soft), TextDecorations = TextDecorations.Underline };
            var skip = new Tap { Child = skipText, Go = () => ShowPage(6), VerticalAlignment = VerticalAlignment.Center, Padding = new Thickness(4, 2, 4, 2) };
            System.Windows.Automation.AutomationProperties.SetName(skip, "건너뛰기");
            skip.GotKeyboardFocus += delegate { skipText.Foreground = Ui.B(Ui.Red); };
            skip.LostKeyboardFocus += delegate { skipText.Foreground = Ui.B(Ui.Soft); };
            var left = Ui.Row(14, Dots(5), skip);
            var prev = Secondary("← 이전", () => { tip = Math.Max(0, tip - 1); ShowPage(5); });
            prev.SetEnabled(tip > 0);
            var next = tip < 3 ? Primary("다음 →", () => { tip++; ShowPage(5); }) : Primary("다 알았어요!", () => ShowPage(6));
            SetFooter(left, prev, next);
            next.Focus();
        }

        // ---------- 7. done ----------
        void PageDone()
        {
            SetTitleRight(false, true);
            var stars = Ui.Row(10, Ui.Head("★", 20, Ui.Red), Ui.Head("★", 20, Ui.C("#F2B53A")), Ui.Head("★", 20, Ui.C("#6F8AD0")));
            stars.HorizontalAlignment = HorizontalAlignment.Center;
            string mine = "bear";
            for (int i = 0; i < Pets.GetLength(0); i++) if (Pets[i, 0] == skin) mine = Pets[i, 1];
            var friends = new StackPanel { Orientation = Orientation.Horizontal, HorizontalAlignment = HorizontalAlignment.Center, Height = 108 };
            // the chosen friend big in the middle, four others around it (never the same one twice)
            var others = new List<string>();
            foreach (var o in new[] { "rabbit", "cat", "penguin", "donut", "duck", "bear" }) if (o != mine && others.Count < 4) others.Add(o);
            var row = new List<string> { others[0], others[1], mine == "bear" ? "bear_happy" : mine, others[2], others[3] };
            foreach (var k in row)
            {
                var p = Ui.Pic(k, k == "bear_happy" || k == mine ? 100 : 56);
                p.VerticalAlignment = VerticalAlignment.Bottom; p.Margin = new Thickness(9, 0, 9, 0);
                friends.Children.Add(p);
            }
            var h = Ui.Head(updating ? "새 버전으로 바꿨어요!" : "설치 끝! 이제 화면에서 만나요", 30, Ui.Brown); h.HorizontalAlignment = HorizontalAlignment.Center;
            string who = skin + (HasBatchim(skin) ? "이가" : "가");
            string later = autostart ? "다음에 컴퓨터를 켜면 " + who + " 나와요." : (shortcut ? "바탕화면의 뭉치 아이콘을 누르면 " + who + " 나와요." : "설치 프로그램을 다시 실행하면 만날 수 있어요.");
            var p2 = Ui.Text(meetNow ? "완료를 누르면 " + who + " 화면 위로 폴짝 떨어져요. 우클릭하면 메뉴가 나와요." : later, 15, Ui.Soft); p2.HorizontalAlignment = HorizontalAlignment.Center;
            // "meet now" check box, on by default
            var tick = new TextBlock { Text = meetNow ? "✓" : "", FontWeight = FontWeights.Bold, FontSize = 15, Foreground = Brushes.White, HorizontalAlignment = HorizontalAlignment.Center, VerticalAlignment = VerticalAlignment.Center, Margin = new Thickness(0, -2, 0, 0) };
            var boxMark = new Border { Width = 24, Height = 24, CornerRadius = new CornerRadius(7), BorderBrush = Ui.B(Ui.Brown), BorderThickness = new Thickness(3), Background = Ui.B(meetNow ? "#7CC46A" : "#FFFFFF"), Child = tick };
            var label = Ui.Head("지금 바로 뭉치 만나기", 15, Ui.Brown); label.VerticalAlignment = VerticalAlignment.Center;
            var check = Ui.Row(10, boxMark, label);
            var checkHit = new Tap { Child = check, Padding = new Thickness(6, 4, 6, 4), CornerRadius = new CornerRadius(10), BorderThickness = new Thickness(2), BorderBrush = Brushes.Transparent, Role = "check" };
            System.Windows.Automation.AutomationProperties.SetName(checkHit, "지금 바로 뭉치 만나기" + (meetNow ? " 켜짐" : " 꺼짐"));
            checkHit.Go = () => { meetNow = !meetNow; refocus = "meet"; ShowPage(6); };
            if (refocus == "meet") Dispatcher.BeginInvoke((Action)(() => checkHit.Focus()), DispatcherPriority.Loaded);
            checkHit.GotKeyboardFocus += delegate { checkHit.BorderBrush = Ui.B(Ui.Red); };
            checkHit.LostKeyboardFocus += delegate { checkHit.BorderBrush = Brushes.Transparent; };
            var col = Ui.Col(10, stars, h, p2, friends);
            col.Margin = new Thickness(0, 6, 0, 0);
            body.Content = col;
            var done = Primary("완료", Close);
            SetFooter(Dots(6), checkHit, done);
            if (refocus != "meet") done.Focus();
        }

        bool installedOk;

        // after a good install: wake the pet (through the log-on task when there is one, so it runs as it will every day)
        void StartPet()
        {
            if (!installedOk || !meetNow || petStarted) return;
            petStarted = true;
            string petDir = System.IO.Path.Combine(root, ".claude", "pixel-pet");
            string script = System.IO.Path.Combine(petDir, "desktop_pet.pyw");
            try
            {
                if (testRoot != null)  // a test install: only say what would run
                    File.WriteAllText(System.IO.Path.Combine(testRoot, "would-start.txt"), (autostart ? "task" : pythonw + " " + script), Encoding.UTF8);
                else if (autostart)
                    Process.Start(new ProcessStartInfo("schtasks.exe", "/run /tn 뭉치") { UseShellExecute = false, CreateNoWindow = true });
                else if (pythonw != null)
                    Process.Start(new ProcessStartInfo(pythonw, "\"" + script + "\"") { WorkingDirectory = petDir, UseShellExecute = false });
            }
            catch (Exception) { }
        }

        string refocus;
        Tap Card(UIElement child, bool on, Thickness pad, string name, string role, Action go)
        {
            var t = new Tap { Child = child, Background = Ui.B(on ? "#FFE3DD" : "#FFFFFF"), BorderBrush = Ui.B(on ? "#E0605A" : "#E3C893"),
                              BorderThickness = new Thickness(3), CornerRadius = new CornerRadius(16), Padding = pad, Role = role };
            System.Windows.Automation.AutomationProperties.SetName(t, name);
            t.Go = () => { refocus = name; go(); };
            t.GotKeyboardFocus += delegate { t.BorderBrush = Ui.B(Ui.Red); };
            t.LostKeyboardFocus += delegate { t.BorderBrush = Ui.B(on ? "#E0605A" : "#E3C893"); };
            if (refocus == name) Dispatcher.BeginInvoke((Action)(() => t.Focus()), DispatcherPriority.Loaded);
            return t;
        }

        static bool HasBatchim(string word)
        {
            char c = word[word.Length - 1];
            return c >= 0xAC00 && c <= 0xD7A3 && (c - 0xAC00) % 28 != 0;
        }

        // ---------- pictures of each screen, for checking the design ----------
        public void SnapAll()
        {
            Directory.CreateDirectory(SnapDir);
            Action<string> snap = name =>
            {
                var el = (FrameworkElement)Content;
                el.Measure(new Size(Width, Height));
                el.Arrange(new Rect(0, 0, Width, Height));
                el.UpdateLayout();
                UpdateBar();
                el.UpdateLayout();
                var rtb = new RenderTargetBitmap((int)Width, (int)Height, 96, 96, PixelFormats.Pbgra32);
                var bg = new Border { Width = Width, Height = Height, Background = Ui.B("#8A9BB8") };
                var holder = new Grid(); Content = null; holder.Children.Add(bg); holder.Children.Add(el);
                holder.Measure(new Size(Width, Height)); holder.Arrange(new Rect(0, 0, Width, Height)); holder.UpdateLayout();
                rtb.Render(holder);
                holder.Children.Remove(el); Content = el;
                var enc = new PngBitmapEncoder(); enc.Frames.Add(BitmapFrame.Create(rtb));
                using (var f = File.Create(System.IO.Path.Combine(SnapDir, name + ".png"))) enc.Save(f);
            };
            ShowPage(0); snap("1-welcome");
            ShowPage(1); snap("2-friend");
            skin = "고양이"; ShowPage(1); snap("2-friend-cat"); skin = "곰돌이";
            ShowPage(2); snap("3-ai");
            ai = "custom"; ShowPage(2); snap("3-ai-custom"); ai = "claude";
            bool real = hasClaude; hasClaude = true; ShowPage(3); snap("4-settings"); hasClaude = real;
            ShowPage(4); stepNow = 2; shown = 45; DrawSteps(); snap("5-installing");
            shown = 100; installDone = true; DrawSteps(); snap("5-installing-100"); installDone = false;
            shown = 0; stepNow = 1; DrawSteps(); snap("5-installing-0");
            stepNow = 1; stepText = "Python 설치 중"; shown = 18; DrawSteps(); snap("5-installing-python");
            for (tip = 0; tip < 4; tip++) { ShowPage(5); snap("6-tutorial-" + (tip + 1)); }
            tip = 0;
            ShowPage(6); snap("7-done");
            skin = "고양이"; meetNow = false; ShowPage(6); snap("7-done-cat-off"); skin = "곰돌이"; meetNow = true;
            log.Add("winget: 설치하지 못했어요"); ShowPage(4); PageFailed(); snap("8-failed");
        }
    }
}
