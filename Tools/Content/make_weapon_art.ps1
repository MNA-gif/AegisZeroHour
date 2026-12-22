# Workbench screen art (GDD 4.11): turns the side captures of the weapon models (Saved/WeaponArt/<Name>_col.png base colour,
# <Name>_nrm.png normals; orthographic SceneCapture2D, 1600 px) into inked 2D illustrations and grey-able silhouettes, 1024x512.
# Output: Tools/Content/UI/Workbench/. Import with Tools/Content/setup_workbench_ui.py.
Add-Type -AssemblyName System.Drawing
Add-Type -ReferencedAssemblies System.Drawing -TypeDefinition @'
using System;using System.Drawing;using System.Drawing.Imaging;using System.Runtime.InteropServices;
public static class Ill{
 static byte[] Rd(string f,out int w,out int h){using(var b=new Bitmap(f)){w=b.Width;h=b.Height;var l=b.LockBits(new Rectangle(0,0,w,h),ImageLockMode.ReadOnly,PixelFormat.Format32bppArgb);var a=new byte[w*h*4];Marshal.Copy(l.Scan0,a,0,a.Length);b.UnlockBits(l);return a;}}
 public static string Go(string c,string n,string o,bool flip,double gain){
  int w,h;var A=Rd(c,out w,out h);var N=Rd(n,out w,out h);var m=new bool[w*h];
  for(int i=0;i<w*h;i++)m[i]=N[i*4]+N[i*4+1]+N[i*4+2]+A[i*4]+A[i*4+1]+A[i*4+2]>6;
  var R=new byte[w*h*4];int x0=w,x1=0,y0=h,y1=0;
  // smooth colour (edge keeping): 5x5 mean of similar pixels
  for(int y=3;y<h-3;y++)for(int x=3;x<w-3;x++){int p=y*w+x;
   bool near=false;for(int j=-3;j<=3&&!near;j++)for(int i=-3;i<=3;i++)if(i*i+j*j<=10&&m[p+j*w+i]){near=true;break;}
   if(!near)continue;
   if(x<x0)x0=x;if(x>x1)x1=x;if(y<y0)y0=y;if(y>y1)y1=y;
   int q=p*4;R[q+3]=255;
   if(!m[p]){R[q]=14;R[q+1]=9;R[q+2]=7;continue;}
   double sb=0,sg=0,sr=0,k=0;for(int j=-3;j<=3;j++)for(int i=-3;i<=3;i++){int t=(p+j*w+i);if(!m[t])continue;t*=4;int d=Math.Abs(A[t]-A[q])+Math.Abs(A[t+1]-A[q+1])+Math.Abs(A[t+2]-A[q+2]);if(d>70)continue;sb+=A[t];sg+=A[t+1];sr+=A[t+2];k++;}
   sb/=k;sg/=k;sr/=k;double L=(0.3*sr+0.59*sg+0.11*sb)*gain+16;
   // light from above: the green/blue channels hold side/up facing normals
   double up=N[q]/255.0;L*=0.78+0.5*up;
   double[] st={26,48,76,108,146,188,226};double L2=st[0];foreach(var s in st)if(Math.Abs(s-L)<Math.Abs(L2-L))L2=s;
   double l0=Math.Max(6,0.3*sr+0.59*sg+0.11*sb);double f=L2/l0;
   double g=0;for(int ch=0;ch<3;ch++){g+=Math.Abs(N[q+4+ch]-N[q-4+ch])+Math.Abs(N[q+w*4+ch]-N[q-w*4+ch]);g+=0.7*(Math.Abs(A[q+4+ch]-A[q-4+ch])+Math.Abs(A[q+w*4+ch]-A[q-w*4+ch]));}
   double e=Math.Max(0,Math.Min(1,(g-150)/220))*0.85;
   double mix=0.88;double b2=(sb*f*mix+L2*1.04*(1-mix))*(1-e)+12*e,g2=(sg*f*mix+L2*(1-mix))*(1-e)+8*e,r2=(sr*f*mix+L2*0.95*(1-mix))*(1-e)+6*e;
   R[q]=(byte)Math.Min(255,b2);R[q+1]=(byte)Math.Min(255,g2);R[q+2]=(byte)Math.Min(255,r2);}
  using(var b=new Bitmap(w,h,PixelFormat.Format32bppArgb)){var l=b.LockBits(new Rectangle(0,0,w,h),ImageLockMode.WriteOnly,PixelFormat.Format32bppArgb);Marshal.Copy(R,0,l.Scan0,R.Length);b.UnlockBits(l);
   using(var z=b.Clone(new Rectangle(x0,y0,x1-x0+1,y1-y0+1),PixelFormat.Format32bppArgb)){if(flip)z.RotateFlip(RotateFlipType.RotateNoneFlipX);z.Save(o);return z.Width+"x"+z.Height;}}}
}
'@
$d=Join-Path $PSScriptRoot '..\..\Saved\WeaponArt\'
foreach($k in @(@('Wraith',$false,1.5),@('Breacher',$false,1.15),@('Kodiak',$true,1.0),@('Vektor',$false,0.95),@('LyraShotgun',$false,1.5))){ $k[0]+' '+[Ill]::Go($d+$k[0]+'_col.png',$d+$k[0]+'_nrm.png',$d+'ill_'+$k[0]+'.png',$k[1],$k[2]) }
$out=Join-Path $PSScriptRoot 'UI\Workbench\'
Add-Type -ReferencedAssemblies System.Drawing -TypeDefinition @'
using System;using System.Drawing;using System.Drawing.Imaging;using System.Drawing.Drawing2D;
public static class Fit{public static void Go(string src,string art,string sil,bool blue){using(var s=new Bitmap(src))for(int k=0;k<2;k++)using(var b=new Bitmap(1024,512,PixelFormat.Format32bppArgb)){
 double f=Math.Min(1000.0/s.Width,488.0/s.Height);int w=(int)(s.Width*f),h=(int)(s.Height*f);using(var g=Graphics.FromImage(b)){g.InterpolationMode=InterpolationMode.HighQualityBicubic;g.PixelOffsetMode=PixelOffsetMode.HighQuality;
 var m=new ColorMatrix();if(k==1){m.Matrix00=m.Matrix11=m.Matrix22=0;m.Matrix40=m.Matrix41=m.Matrix42=1;}else if(blue){m.Matrix00=0.72f;m.Matrix11=1.0f;m.Matrix22=1.35f;}
 var ia=new ImageAttributes();ia.SetColorMatrix(m);g.DrawImage(s,new Rectangle((1024-w)/2,(512-h)/2,w,h),0,0,s.Width,s.Height,GraphicsUnit.Pixel,ia);}b.Save(k==0?art:sil,ImageFormat.Png);}}}
'@
foreach($p in @(@('Wraith','Wraith'),@('Breacher','Breacher'),@('Kodiak','Kodiak'),@('Vektor','Vektor'),@('LyraShotgun','ARC9'))){ [Fit]::Go($d+'ill_'+$p[0]+'.png',$out+'T_WB_'+$p[1]+'.png',$out+'T_WB_'+$p[1]+'_Shape.png',$p[1] -eq 'ARC9') }
