// Independent shortest-program enumerator. Stdin consists solely of paid observations.
// Integer algebra over a through h, each used at most once. Operators +, *, and truncated -.
using System;
using System.Diagnostics;
using System.Runtime.CompilerServices;
class ExactPool {
    const int All = 20775840, Small = 59424, Medium = 1234976;
    const int Show = 32;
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
    int needed,limit;
    Random select;
    int[] counts = new int[7],first_hit = new int[7];
    int[,] result = new int[7,Show];
    long[] comparisons = new long[7];
    int CAP;
    void Hit(int i,int k){
        if(counts[k]==0)first_hit[k]=i;
        int slot=counts[k]++;
        if(slot>=Show)slot=select.Next(slot+1);
        if(slot<Show)result[k,slot]=i;
    }
    void Enumerate(int maximum){
        Array.Clear(counts,0,counts.Length);
        Array.Clear(comparisons,0,comparisons.Length);
        CAP=0;
        for(int i=0;i<8;i++)first[i]=memo[i];
        for(int k=1;k<=maximum;k++){
            int last=at[k];
            if(k>=2 && k<=4){
                for(int j=0;j<needed*Small;j+=Small){
                    for(int i=at[k-1];i<last;i++){
                        int a=memo[j+lhs[i]],b=memo[j+rhs[i]];
                        int t=op[i];
                        memo[j+i]=t==0?a+b:t==1?a*b:a>b?a-b:0;
                    }
                }
            }
            long used=0;
            for(int i=at[k-1];i<last;i++){
                int u=lhs[i],v=rhs[i],t=op[i],r;
                if(k<=4)r=first[i]=memo[i];
                else {
                    int a=first[u],b=first[v];
                    r=t==0?a+b:t==1?a*b:a>b?a-b:0;
                    if(k==5)first[i]=r;
                }
                used++;
                if(r!=y[0])continue;
                int seen=1;
                for(int j=1;j<needed;j++){
                    int offset=j*Small;
                    if(k<=4)r=memo[offset+i];
                    else{
                        int a=Sub(u,offset),b=Sub(v,offset);
                        r=t==0?a+b:t==1?a*b:a>b?a-b:0;
                    }
                    used++;
                    if(r!=y[j])break;
                    ++seen;
                }
                if(seen==needed)Hit(i,k);
            }
            CAP=k;comparisons[k]=used;
            if(counts[k]>0 && limit==1)break;
        }
    }
    void Process(string line,int maximum){
        string[] row=line.Split(' ');
        needed=int.Parse(row[0]);limit=int.Parse(row[1]);select=new Random(int.Parse(row[2]));
        if(needed<1||needed>64||row.Length!=needed*9+3) throw new Exception("invalid input");
        for(int j=0;j<needed;j++){
            int p=9*j+3;
            for(int u=0;u<8;u++){
                int val=int.Parse(row[p+u]);
                if(val<0||val>7)throw new Exception("outside support");
                memo[j*Small+u]=val;
            }
            y[j]=int.Parse(row[p+8]);
        }
        var watch=Stopwatch.StartNew();
        Enumerate(maximum);
        watch.Stop();
        string s=at[CAP]+" "+watch.Elapsed.TotalMilliseconds.ToString("F4",System.Globalization.CultureInfo.InvariantCulture)+" "+string.Join(",",comparisons);
        for(int d=1;d<=CAP;d++){
            s+="|"+counts[d];
            if(counts[d]>0)s+=" "+Word(first_hit[d]);
            for(int i=0;i<Math.Min(Show,counts[d]);i++)s+=" "+Word(result[d,i]);
        }
        Console.WriteLine(s);
        Console.Out.Flush();
    }
    public static void Main(string[] args){
        int maximum=int.Parse(args[0]);
        if(maximum<1||maximum>6)throw new Exception("size");
        var maker=new ExactPool();
        maker.Catalog();
        string line;
        while((line=Console.ReadLine())!=null)maker.Process(line,maximum);
    }
}
