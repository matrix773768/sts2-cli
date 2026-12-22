// Independent shortest-program enumerator. Stdin consists solely of paid observations.
// Integer algebra over a through h, each used at most once. Operators +, *, and truncated -.
using System;
using System.Diagnostics;
using System.Runtime.CompilerServices;
class ShapeScope {
    const int All = 20775840, Small = 59424, Medium = 1234976;
    const int Show = 16;
    int[] lhs = new int[All], rhs = new int[All];
    byte[] op = new byte[All];
    int[] start=new int[256],end=new int[256],at=new int[7];
    int[] first = new int[Medium];
    int[] memo = new int[64*Small];
    int[] y = new int[64];
    static int Pop(int i){int n=0; while(i>0){i&=i-1;++n;} return n;}
    void Catalog(){
        int pos=0;
        for(int k=1;k<=6;k++){
            for(int mask=1;mask<256;mask++){
                if(Pop(mask)!=k)continue;
                start[mask]=pos;
                if(k==1){op[pos++]=3;}
                else {
                    int minbit=mask & -mask;
                    for(int t=0;t<3;t++)
                    for(int a=1;a<mask;a++){
                        if((a & mask)!=a || (t<2 && (a&minbit)==0)) continue;
                        int b=mask^a;
                        for(int i=start[a];i<end[a];i++){
                            if(t<2 && op[i]==t) continue;
                            for(int j=start[b];j<end[b];j++){
                                lhs[pos]=i;rhs[pos]=j;op[pos]=(byte)t;pos++;
                            }
                        }
                    }
                }
                end[mask]=pos;
            }
            at[k]=pos;
        }
        var check=new int[]{0,8,120,2584,Small,Medium,All};
        for(int k=1;k<=6;k++) if(at[k]!=check[k])throw new Exception(k+" "+at[k]);
    }
    string Word(int id){
        if(id<8)return ((char)(97+id)).ToString();
        return Word(lhs[id])+Word(rhs[id])+"+*-"[op[id]];
    }
    [MethodImpl(MethodImplOptions.AggressiveInlining)]
    int Sub(int id,int offset){
        if(id<Small)return memo[offset+id];
        int a=memo[offset+lhs[id]],b=memo[offset+rhs[id]];
        int t=op[id];
        return t==0?a+b:t==1?a*b:a>b?a-b:0;
    }
    int[] levels=new int[4],counts=new int[4],result=new int[4];
    void Hit(int i,int k,int slot){
        if(levels[slot]==0){levels[slot]=k;result[slot]=i;}
        if(levels[slot]==k)counts[slot]++;
    }
    void Process(string line){
        string[] row=line.Split(' ');
        if(row.Length!=576)throw new Exception("invalid input");
        for(int j=0;j<64;j++){
            for(int u=0;u<8;u++){
                int val=int.Parse(row[9*j+u]);
                if(val<0||val>7)throw new Exception("outside support");
                memo[j*Small+u]=val;
            }
            y[j]=int.Parse(row[9*j+8]);
        }
        Array.Clear(levels,0,4);Array.Clear(counts,0,4);
        int special=0;
        long tested=0;
        for(int i=0;i<8;i++)first[i]=memo[i];
        for(int k=1;k<=6;k++){
            int last=at[k];
            if(k>=2 && k<=4){
                for(int j=0;j<64*Small;j+=Small){
                    for(int i=at[k-1];i<last;i++){
                        int a=memo[j+lhs[i]],b=memo[j+rhs[i]];
                        int t=op[i];
                        memo[j+i]=t==0?a+b:t==1?a*b:a>b?a-b:0;
                    }
                }
            }
            for(int i=at[k-1];i<last;i++){
                int u=lhs[i],v=rhs[i],t=op[i],r;
                bool both=k==6 && u>=120 && u<2584 && v>=120 && v<2584 && (t==2 || op[v]!=t);
                if(both)special++;
                if(k<=4)r=first[i]=memo[i];
                else{
                    int a=first[u],b=first[v];
                    r=t==0?a+b:t==1?a*b:a>b?a-b:0;
                    if(k==5)first[i]=r;
                }
                tested++;
                if(r!=y[0])continue;
                int seen=1;
                for(int j=1;j<64;j++){
                    int off=j*Small;
                    if(k<=4)r=memo[off+i];
                    else{
                        int a=Sub(u,off),b=Sub(v,off);
                        r=t==0?a+b:t==1?a*b:a>b?a-b:0;
                    }
                    tested++;
                    if(r!=y[j])break;
                    seen++;
                }
                if(seen>=16){
                    Hit(i,k,0);if(!both)Hit(i,k,1);
                    if(seen==64){Hit(i,k,2);if(!both)Hit(i,k,3);}
                }
            }
        }
        string text=tested+" "+special;
        for(int j=0;j<4;j++)text+="|"+levels[j]+" "+counts[j]+" "+(levels[j]==0?"_":Word(result[j]));
        Console.WriteLine(text);
    }
    public static void Main(){
        var timer=ProcessTime();
        ShapeScope worker=new ShapeScope();
        worker.Catalog();
        string line;
        while((line=Console.ReadLine())!=null)worker.Process(line);
        Console.WriteLine("cpu_ms "+(ProcessTime()-timer).TotalMilliseconds.ToString("F4",System.Globalization.CultureInfo.InvariantCulture));
    }
    static TimeSpan ProcessTime(){return System.Diagnostics.Process.GetCurrentProcess().TotalProcessorTime;}
}
