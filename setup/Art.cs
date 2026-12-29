using System;
using System.Drawing;
using System.Drawing.Drawing2D;
using System.Drawing.Text;
using System.Windows.Forms;

namespace MirageSetup
{
    internal static class Art
    {
        public static Color C(int rgb) { return Color.FromArgb(unchecked((int)0xff000000)|rgb); }
        public static readonly Color Bg=C(0x242936), Panel=C(0x1f2430), Text=C(0xebe8df),
            Dim=C(0xadb5c4), Soft=C(0x8792a9), Gold=C(0xffcc66), Mint=C(0x95dfc3),
            Blue=C(0x78c9f4), Stroke=C(0x3b4354);

        public static void Init(Graphics g,float scale)
        {
            g.SmoothingMode=SmoothingMode.AntiAlias;
            g.TextRenderingHint=TextRenderingHint.AntiAliasGridFit;
            g.ScaleTransform(scale,scale);
        }

        public static void Label(Graphics g,string text,float x,float y,float w,float h,
            float size,Color color,bool bold=false,bool center=false,bool multi=false,string face="Microsoft YaHei UI")
        {
            using(var f=new Font(face,size,bold?FontStyle.Bold:FontStyle.Regular,GraphicsUnit.Pixel))
            using(var brush=new SolidBrush(color))
            using(var fmt=new StringFormat())
            {
                fmt.Alignment=center?StringAlignment.Center:StringAlignment.Near;
                fmt.LineAlignment=StringAlignment.Center;
                fmt.Trimming=StringTrimming.EllipsisCharacter;
                if(!multi) fmt.FormatFlags=StringFormatFlags.NoWrap;
                g.DrawString(text,f,brush,new RectangleF(x,y,w,h),fmt);
            }
        }

        public static void Box(Graphics g,float x,float y,float w,float h,float r,Color fill,Color edge)
        {
            using(var path=new GraphicsPath())
            using(var brush=new SolidBrush(fill))
            using(var pen=new Pen(edge,1))
            {
                float d=r*2;
                path.AddArc(x,y,d,d,180,90);
                path.AddArc(x+w-d,y,d,d,270,90);
                path.AddArc(x+w-d,y+h-d,d,d,0,90);
                path.AddArc(x,y+h-d,d,d,90,90);
                path.CloseFigure();
                g.FillPath(brush,path);
                if(edge.A>0) g.DrawPath(pen,path);
            }
        }

        public static void Line(Graphics g, Color color, float weight, params float[] xy)
        {
            using(var pen=new Pen(color,weight))
            {
                pen.StartCap=pen.EndCap=LineCap.Round;
                pen.LineJoin=LineJoin.Round;
                for(int i=0;i+3<xy.Length;i+=2)
                    g.DrawLine(pen,xy[i],xy[i+1],xy[i+2],xy[i+3]);
            }
        }

        public static void Disc(Graphics g,Color color,float x,float y,float r)
        {
            using(var b=new SolidBrush(color)) g.FillEllipse(b,x-r,y-r,2*r,2*r);
        }

        static void Ridge(Graphics g,int color,params int[] pts)
        {
            Point[] p=new Point[pts.Length/2+2];
            for(int i=0;i<pts.Length;i+=2) p[i/2]=new Point(pts[i],pts[i+1]);
            p[p.Length-2]=new Point(284,536);
            p[p.Length-1]=new Point(0,536);
            using(var b=new SolidBrush(C(color))) g.FillPolygon(b,p);
        }

        public static void Landscape(Graphics g)
        {
            var original=g.Save();
            g.SetClip(new Rectangle(0,0,284,536));
            using(var grad=new LinearGradientBrush(new Rectangle(0,0,284,405),C(0x191f2c),C(0x394462),90f))
                g.FillRectangle(grad,0,0,284,405);
            using(var circle=new GraphicsPath())
            {
                circle.AddEllipse(-5,167,354,354);
                using(var glow=new PathGradientBrush(circle)){
                    glow.CenterColor=Color.FromArgb(103,242,146,104);
                    glow.SurroundColors=new[]{Color.FromArgb(0,251,147,105)};
                    g.FillPath(glow,circle);
                }
            }
            var rand=new Random(72);
            for(int i=0;i<75;i++){
                int x=rand.Next(8,281), y=rand.Next(6,350);
                if(y<190 && x<235)continue;
                Disc(g,Color.FromArgb(rand.Next(60,176),230,224,205),x,y,(float)rand.NextDouble()*.95f+.25f);
            }
            foreach(Point p in new[]{new Point(53,248),new Point(246,59),new Point(230,211)}){
                Line(g,Gold,1,p.X-3,p.Y,p.X+3,p.Y);
                Line(g,Gold,1,p.X,p.Y-4,p.X,p.Y+4);
            }
            using(var sun=new LinearGradientBrush(new Rectangle(106,244,128,128),C(0xffdb82),C(0xf5846b),90f))
                g.FillEllipse(sun,106,244,128,128);
            for(int i=0;i<6;i++) Line(g,C(0x685266),1.3f+i*.5f,106,306+i*9,234,306+i*9);
            Ridge(g,0x62607b,0,314,42,298,67,311,89,339,113,353,153,327,168,335,204,306,225,318,260,291,286,303);
            Ridge(g,0x424660,0,283,31,302,51,297,84,330,128,356,168,375,203,381,256,343,288,348);
            Ridge(g,0x303952,0,341,48,371,89,391,138,401,199,358,220,355,247,332,285,315);
            Ridge(g,0x222c43,0,326,45,352,77,359,131,393,186,404,239,421,286,456);
            Ridge(g,0x1a2031,0,459,32,456,91,437,145,429,213,391,252,384,286,359);
            Ridge(g,0x141b2b,0,402,35,419,77,436,114,442,175,464,215,467,286,491);
            // Thin twilight highlights along the crest.
            Line(g,C(0xb88178),1,32,303,51,297,84,330,111,346);
            Line(g,C(0xb37f77),1,188,367,199,358,220,355,247,332);
            Line(g,Gold,3,36,49,47,32,59,49);
            Line(g,Gold,3,53,49,64,32,75,49);
            Label(g,"Sublime",31,72,245,50,40,Text,true,false,false,"Segoe UI");
            Label(g,"Mirage",31,117,240,52,42,Gold,true,false,false,"Segoe UI");
            Label(g,"Ayu Mirage  ·  中文预设",34,184,242,24,14,Dim);
            Label(g,"v"+Profile.ReleaseVersion+"    /    Windows x64",34,485,242,23,13,Dim,false,false,false,"Segoe UI");
            g.Restore(original);
        }
    }

    internal sealed class Choice : Button
    {
        public string Description,Subtitle;
        public bool Selected, Hover;
        public float ScaleFactor;
        public string Kind;
        public Choice(string kind,string label,string description,float scale)
        {
            Kind=kind; Description=description; Text=label; ScaleFactor=scale;
            AccessibleName=label; AccessibleDescription=description;
            FlatStyle=FlatStyle.Flat; FlatAppearance.BorderSize=0;
            BackColor=Art.Bg; Cursor=Cursors.Hand;
            SetStyle(ControlStyles.AllPaintingInWmPaint|ControlStyles.UserPaint|ControlStyles.OptimizedDoubleBuffer,true);
        }
        protected override void OnMouseEnter(EventArgs e){ Hover=true; Invalidate(); base.OnMouseEnter(e); }
        protected override void OnMouseLeave(EventArgs e){ Hover=false; Invalidate(); base.OnMouseLeave(e); }
        protected override void OnPaint(PaintEventArgs e)
        {
            var g=e.Graphics;
            g.Clear(Art.Bg);
            Art.Init(g,ScaleFactor);
            float w=Width/ScaleFactor,h=Height/ScaleFactor;
            Color edge=Focused && ShowFocusCues ? Art.Blue : Color.Transparent;
            if(Kind=="switch" || Kind=="repair" || Kind=="restore"){
                bool hot=Enabled && Hover;
                Color accent=!Enabled?Art.Soft:Kind=="restore"?Art.C(0xffaa94):Art.Blue;
                Art.Box(g,1,1,w-2,h-2,7,hot?Art.C(0x303849):Art.Bg,
                    edge.A>0?edge:hot?accent:Art.Stroke);
                // Center the icon and its caption as one unit at every DPI.
                float x=(w-Text.Length*14-26)/2, y=h/2;
                var state=g.Save();
                g.TranslateTransform(x+8,y);
                if(Kind=="switch"){
                    Art.Line(g,accent,1.5f,-7,-3,7,-3,3,-7);
                    Art.Line(g,accent,1.5f,7,3,-7,3,-3,7);
                }else if(Kind=="repair"){
                    Art.Box(g,-5.5f,-8,11,16,5,Color.Transparent,accent);
                    Art.Line(g,accent,1.6f,0,-4,0,-1);
                }else{
                    using(var pen=new Pen(accent,1.5f))g.DrawArc(pen,-6.5f,-6.5f,13,13,145,-296);
                    Art.Line(g,accent,1.5f,-7,-7,-7,-2,-2,-2);
                }
                g.Restore(state);
                Art.Label(g,Text,x+24,0,w-x-24,h,14,!Enabled?Art.Soft:hot?accent:Art.Text);
            }else if(Kind=="component"){
                Art.Box(g,1,1,w-2,h-2,7,Hover?Art.C(0x323949):Art.Panel,edge);
                Art.Label(g,Text,14,0,145,h,14,Art.Text);
                Art.Label(g,Subtitle,160,0,w-278,h,13,Art.Dim);
                Art.Label(g,Description,w-117,0,85,h,13,Selected?Art.Mint:Art.Blue,false,true);
                Art.Line(g,Art.Soft,1.5f,w-22,h/2-4,w-18,h/2,w-22,h/2+4);
            }else if(Kind=="folder"){
                Art.Box(g,1,1,w-2,h-2,6,Hover?Art.C(0x323949):Art.Panel,edge);
                Art.Line(g,Art.Gold,1.5f,14,24,14,12,20,12,22,14,30,14,30,24,14,24);
                Art.Label(g,Text,42,0,w-76,h,14,Art.Text);
                if(!String.IsNullOrEmpty(Description))Art.Label(g,Description,w-174,0,140,h,13,Art.Dim,false,true);
                Art.Line(g,Art.Soft,1.5f,w-22,14,w-18,18,w-22,22);
            }else if(Kind=="check"){
                Art.Box(g,4,12,16,16,4,Selected?Art.Gold:Art.Panel,
                    (Hover || edge.A>0)?Art.Blue:Selected?Art.Gold:Art.Soft);
                if(Selected)Art.Line(g,Art.Panel,1.9f,8,20,11,23,17,17);
                Art.Label(g,Text,28,0,w-29,h,13.5f,Hover?Art.Text:Art.Dim);
            }else if(Kind=="mode" || Kind=="theme"){
                Color ink=Selected ? Art.Gold : Art.Blue;
                Art.Box(g,1,1,w-2,h-2,10,Selected?Art.C(0x34323a):Hover?Art.C(0x2d3444):Art.Panel,
                    edge.A>0?edge:Selected?Art.Gold:Hover?Art.Soft:Art.Stroke);
                Art.Box(g,17,21,40,40,9,Selected?Art.C(0x4c4135):Art.C(0x27394c),Color.Transparent);
                if(Kind=="mode"){
                    Art.Line(g,ink,2,32,35,26,41,32,47);
                    Art.Line(g,ink,2,42,35,48,41,42,47);
                    Art.Line(g,ink,1.8f,35,49,39,33);
                }else{
                    using(var pen=new Pen(ink,1.7f)){
                        g.DrawRectangle(pen,27,32,20,17);
                        g.DrawLine(pen,27,37,47,37);
                        g.DrawLine(pen,34,38,34,49);
                    }
                }
                Art.Label(g,Text,71,14,w-114,26,16,Art.Text,true);
                Art.Label(g,Description,71,40,w-111,28,13,Art.Dim);
                using(var pen=new Pen(Selected?Art.Gold:Art.Soft,1.5f))g.DrawEllipse(pen,w-37,32,18,18);
                if(Selected)Art.Disc(g,Art.Gold,w-28,41,5);
            }else{
                bool primary=Kind=="primary", link=Kind=="link";
                Color fill=primary?(Hover?Art.C(0xffda90):Art.Gold):Hover?Art.C(0x323949):Art.Bg;
                if(!Enabled)fill=Art.Stroke;
                Art.Box(g,1,1,w-2,h-2,7,fill,edge.A>0?edge:primary||link?Color.Transparent:Art.Stroke);
                Art.Label(g,Text,0,0,w,h,link?13:14,!Enabled?Art.Soft:primary?Art.Panel:link?Art.Blue:Art.Text,primary,true);
            }
        }
    }
}
