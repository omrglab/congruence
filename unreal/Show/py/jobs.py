import types
def run_all(jobs):                                  # one queue after the other
    st=dict(i=-1)
    def nx():
        st["i"]+=1
        if st["i"]<len(jobs): jobs[st["i"]]()
    def tk(dt):
        if st["i"]<0: return nx()
        if st["i"]>=len(jobs): unreal.unregister_slate_post_tick_callback(H_[0]); return
        if os.path.exists(OUTD+NOW[0]+"/DONE"): nx()
    H_=[unreal.register_slate_post_tick_callback(tk)]
NOW=[""]
def job(nm,pre,**k):
    def f(): pre(); NOW[0]=nm; mrq(nm,**k)
    return f
def lev(a,b): [c.set_intensity(K*max(q["I"])*(b if q["kind"] else a)) for c,q in LT]
