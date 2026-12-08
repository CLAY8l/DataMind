import { ArrowUpRight, BarChart3, Sparkles } from "lucide-react";
import { Outlet } from "react-router-dom";
import { Brand } from "./Brand";

export function AuthLayout() {
  return (
    <div className="min-h-screen bg-white lg:grid lg:grid-cols-[minmax(0,1fr)_minmax(410px,0.9fr)]">
      <section className="flex min-h-screen flex-col px-6 py-7 sm:px-12 lg:px-16 xl:px-24">
        <Brand />
        <div className="flex flex-1 items-center justify-center py-10">
          <div className="w-full max-w-[410px]">
            <Outlet />
          </div>
        </div>
        <p className="text-center text-xs text-slate-400 lg:text-left">
          © {new Date().getFullYear()} DataMind. All rights reserved.
        </p>
      </section>
      <aside className="relative hidden min-h-screen overflow-hidden bg-[#121a30] p-12 text-white lg:flex lg:flex-col lg:justify-between xl:p-16">
        <div className="absolute -right-36 -top-20 h-[560px] w-[560px] rounded-full border border-white/[0.06]" />
        <div className="absolute -right-8 top-12 h-[400px] w-[400px] rounded-full border border-white/[0.08]" />
        <div className="absolute -bottom-40 -left-36 h-[540px] w-[540px] rounded-full bg-blue-600/20 blur-[100px]" />
        <div className="relative z-10 ml-auto flex items-center gap-2 rounded-full border border-white/10 bg-white/[0.06] px-3 py-1.5 text-xs text-blue-100">
          <Sparkles className="h-3.5 w-3.5 text-violet-300" />
          Intelligence for your next decision
        </div>
        <div className="relative z-10 mx-auto w-full max-w-[540px]">
          <div className="relative rounded-3xl border border-white/10 bg-white/[0.05] p-6 shadow-2xl shadow-black/20 backdrop-blur-sm">
            <div className="mb-6 flex items-start justify-between">
              <div>
                <p className="text-xs text-slate-400">Data visualization preview</p>
                <p className="mt-1 text-lg font-semibold">Your data, in focus</p>
                <span className="mt-2 inline-flex items-center gap-1 rounded-full bg-emerald-400/10 px-2 py-1 text-[11px] font-medium text-emerald-300">
                  <ArrowUpRight className="h-3 w-3" />
                  Insights grounded in your data
                </span>
              </div>
              <div className="rounded-xl bg-blue-400/10 p-2.5 text-blue-300">
                <BarChart3 className="h-5 w-5" />
              </div>
            </div>
            <div className="flex h-40 items-end gap-2 border-b border-l border-white/10 px-3 pb-0">
              {[36, 48, 42, 63, 54, 75, 69, 92, 81, 100, 87, 112].map(
                (height, index) => (
                  <div
                    key={`${height}-${index}`}
                    className="flex-1 rounded-t-sm bg-gradient-to-t from-blue-600/75 to-violet-400/80"
                    style={{ height: `${height}px` }}
                  />
                ),
              )}
            </div>
            <div className="mt-3 flex justify-between text-[10px] text-slate-500">
              <span>JAN</span>
              <span>APR</span>
              <span>JUL</span>
              <span>OCT</span>
            </div>
          </div>
          <h2 className="mt-10 max-w-lg text-3xl font-semibold leading-tight tracking-tight xl:text-[38px]">
            Make confident decisions with data that moves you forward.
          </h2>
          <p className="mt-4 max-w-md text-sm leading-7 text-slate-400">
            Bring your data together, uncover what matters, and turn your next
            question into a clear direction.
          </p>
          <div className="mt-7 flex gap-1">
            {[0, 1, 2].map((item) => (
              <span
                key={item}
                className={`h-1 rounded-full ${
                  item === 0 ? "w-8 bg-blue-400" : "w-2 bg-white/20"
                }`}
              />
            ))}
          </div>
        </div>
        <div className="relative z-10 text-xs text-slate-500">
          Your data. Your decisions. Your edge.
        </div>
      </aside>
    </div>
  );
}
