from AlgorithmImports import *
import json, math


class GridBidir(QCAlgorithm):
    """Two grids in one account. Side 1 = LONG grid on long_symbol (SPY). Side 2 = grid on
    short_symbol, direction set by side2_dir ('short' for a bidirectional/spread book e.g. IVV/QQQ,
    'long' for a hedge overlay e.g. VXX). Each side gets HALF the margin budget so neither starves the
    other. Long grid: buy dips, take-profit one level up. Short grid: short rallies, cover one level
    down. Split realized per side is reported."""

    def initialize(self):
        sd=self.get_parameter("start_date","2021-01-01"); ed=self.get_parameter("end_date","2024-01-01")
        y,m,d=[int(x) for x in sd.split("-")]; self.set_start_date(y,m,d)
        y,m,d=[int(x) for x in ed.split("-")]; self.set_end_date(y,m,d)
        self.set_cash(50000)
        self.STEP=float(self.get_parameter("step_pct",0.25))/100.0
        self.QTY=int(self.get_parameter("shares_per_level",30))
        self.LEV=float(self.get_parameter("leverage",2))
        self.MAXLEV=int(self.get_parameter("max_levels",20))
        self.MARGIN=float(self.get_parameter("margin_frac",1.5))             # combined gross cap; each side gets half
        self.WIN=int(self.get_parameter("window_levels",8))
        if self.LEV<=2: self.set_brokerage_model(BrokerageName.TASTYTRADE,AccountType.MARGIN)
        res=Resolution.MINUTE if self.get_parameter("resolution","minute")=="minute" else Resolution.TICK
        s1=self.add_equity(self.get_parameter("long_symbol","SPY"),res).symbol
        s2=self.add_equity(self.get_parameter("short_symbol","QQQ"),res).symbol
        self.securities[s1].set_leverage(max(self.LEV,1.0)); self.securities[s2].set_leverage(max(self.LEV,1.0))
        self.S1={"id":1,"sym":s1,"dir":"long","base":None,"held":{},"open":{},"close":{},"fill":{},"r":0.0,"maxopen":0,"n":0}
        self.S2={"id":2,"sym":s2,"dir":self.get_parameter("side2_dir","short"),"base":None,"held":{},"open":{},"close":{},"fill":{},"r":0.0,"maxopen":0,"n":0}
        self.ometa={}; self.realized=0.0
        self.peak=50000.0; self.maxdd=0.0; self.min_eq=50000.0; self.trades=[]
        self.exp_sum=0.0; self.exp_n=0

    def lp(self,base,k): return base*((1.0+self.STEP)**k)

    def _grid(self,st,data,e,budget):
        sym=st["sym"]
        if not data.bars.contains_key(sym): return
        p=float(data.bars[sym].close)
        if p<=0: return
        if st["base"] is None: st["base"]=p
        b=st["base"]; long=(st["dir"]=="long")
        cur=int(math.ceil(math.log(p/b)/math.log(1.0+self.STEP))) if long else int(math.floor(math.log(p/b)/math.log(1.0+self.STEP)))
        for k in list(st["open"].keys()):                                   # cancel stale resting orders far outside the window
            if (long and k<cur-self.WIN-3) or ((not long) and k>cur+self.WIN+3):
                try: st["open"][k].cancel()
                except Exception: pass
                st["open"].pop(k,None)
        committed=abs(float(self.portfolio[sym].holdings_value))+sum(self.QTY*self.lp(b,j) for j in st["open"])
        rng=range(cur-1,cur-self.WIN-1,-1) if long else range(cur+1,cur+self.WIN+1)
        for k in rng:
            if k in st["held"] or k in st["open"] or k in st["close"]: continue
            if len(st["held"])+len(st["open"])>=self.MAXLEV: break
            if committed>=budget: break
            q=self.QTY if long else -self.QTY
            tk=self.limit_order(sym,q,round(self.lp(b,k),2))
            st["open"][k]=tk; self.ometa[tk.order_id]=(st["id"],"open",k); committed+=self.QTY*self.lp(b,k)
        st["maxopen"]=max(st["maxopen"],len(st["held"]))

    def on_data(self,data):
        e=float(self.portfolio.total_portfolio_value)
        self.peak=max(self.peak,e); self.maxdd=max(self.maxdd,self.peak-e); self.min_eq=min(self.min_eq,e)
        gross=abs(float(self.portfolio[self.S1["sym"]].holdings_value))+abs(float(self.portfolio[self.S2["sym"]].holdings_value))
        if e>0: self.exp_sum+=gross/e; self.exp_n+=1
        budget=self.MARGIN*e*0.5                                            # half the gross budget to each side
        self._grid(self.S1,data,e,budget)
        self._grid(self.S2,data,e,budget)

    def on_order_event(self,oe):
        if oe.status!=OrderStatus.FILLED: return
        meta=self.ometa.get(oe.order_id)
        if meta is None: return
        sid,role,k=meta; st=self.S1 if sid==1 else self.S2
        sym=st["sym"]; b=st["base"]; long=(st["dir"]=="long"); fp=float(oe.fill_price); trip=None
        if role=="open":
            sz=abs(int(oe.fill_quantity)); st["open"].pop(k,None); st["held"][k]=sz; st["fill"][k]=fp; st["n"]+=1
            cq=-sz if long else sz; ck=k+1 if long else k-1                 # take-profit / cover one level toward profit
            tk=self.limit_order(sym,cq,round(self.lp(b,ck),2)); st["close"][k]=tk; self.ometa[tk.order_id]=(sid,"close",k)
        else:
            st["close"].pop(k,None); sh=st["held"].pop(k,0); ep=st["fill"].pop(k,fp)
            trip=round(((fp-ep) if long else (ep-fp))*abs(int(oe.fill_quantity)),2)
            self.realized+=trip; st["r"]+=trip
        self.trades.append({"t":str(self.time),"book":st["id"],"dir":st["dir"],"role":role,"level":k,
            "fill_price":round(fp,2),"qty":int(oe.fill_quantity),"trip_profit":trip,
            "realized_to_date":round(self.realized,2),"equity":round(float(self.portfolio.total_portfolio_value),2)})

    def on_end_of_algorithm(self):
        for st in (self.S1,self.S2):
            px=float(self.portfolio[st["sym"]].price); long=(st["dir"]=="long")
            for k,sh in list(st["held"].items()):
                ep=st["fill"].get(k,px); trip=round(((px-ep) if long else (ep-px))*sh,2)
                self.realized+=trip; st["r"]+=trip
        self.liquidate()
        fe=float(self.portfolio.total_portfolio_value)
        self.set_runtime_statistic("net_profit_usd",str(round(fe-50000)))
        self.set_runtime_statistic("max_drawdown_usd",str(round(self.maxdd)))
        self.set_runtime_statistic("realized_usd",str(round(self.realized)))
        self.set_runtime_statistic("long_realized_usd",str(round(self.S1["r"])))
        self.set_runtime_statistic("side2_dir",str(self.S2["dir"]))
        self.set_runtime_statistic("side2_realized_usd",str(round(self.S2["r"])))
        self.set_runtime_statistic("max_long_open",str(self.S1["maxopen"]))
        self.set_runtime_statistic("max_side2_open",str(self.S2["maxopen"]))
        self.set_runtime_statistic("n_long_fills",str(self.S1["n"]))
        self.set_runtime_statistic("n_side2_fills",str(self.S2["n"]))
        self.set_runtime_statistic("min_equity",str(round(self.min_eq)))
        self.set_runtime_statistic("avg_exposure",str(round(self.exp_sum/max(1,self.exp_n),3)))
