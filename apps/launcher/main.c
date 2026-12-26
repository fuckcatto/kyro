// Windows x64 GUI entry point for the embedded Python application archive.
typedef unsigned short W;
#define API __attribute__((ms_abi))
API unsigned int GetModuleFileNameW(void*,W*,unsigned int);
API void ExitProcess(unsigned int);
API long long ShellExecuteW(void*,const W*,const W*,const W*,const W*,int);
API int MessageBoxW(void*,const W*,const W*,unsigned);
__attribute__((ms_abi)) void start(void){
    W path[900],args[912]; const W *prefix=L"-3 -I \""; for(int i=0;i<7;i++)args[i]=prefix[i];
    unsigned n=GetModuleFileNameW(0,path,900);
    if(n && n<900){
        for(unsigned i=0;i<n;i++) args[7+i]=path[i];
        args[7+n]='"';
        args[8+n]=0;
        if(ShellExecuteW(0,L"open",L"py.exe",args,0,0)>32)ExitProcess(0);
        if(ShellExecuteW(0,L"open",L"python.exe",args+3,0,0)>32)ExitProcess(0);
    }
    MessageBoxW(0,L"Install Python 3.11 or 3.12 x64 with the Windows launcher, then reopen KyroHub.",L"KyroHub",16);
    ExitProcess(1);
}
