import { Outlet } from "react-router-dom";
import { Brand } from "./Brand";

export function AuthLayout() {
  return (
    <div className="min-h-screen bg-[#fbfaf7] lg:grid lg:grid-cols-[minmax(420px,0.86fr)_minmax(520px,1.14fr)]">
      <section className="flex min-h-screen flex-col px-6 py-7 sm:px-12 lg:px-16 xl:px-20">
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
      <aside className="relative hidden min-h-screen overflow-hidden bg-[#15332f] lg:flex lg:items-center lg:justify-center">
        <div className="absolute inset-0 bg-[radial-gradient(circle_at_78%_18%,rgba(214,155,114,0.28),transparent_26%),radial-gradient(circle_at_18%_82%,rgba(55,151,126,0.24),transparent_30%)]" />
        <div className="relative w-full max-w-[720px] px-10 xl:px-16">
          <img
            src="/auth-data-team.svg"
            alt="A team reviewing data insights together"
            className="mx-auto w-full max-h-[620px] object-contain"
          />
          <div className="mx-auto mt-4 max-w-[520px] text-center">
            <p className="text-2xl font-semibold leading-snug tracking-tight text-white">
              Turn your data into a clear next move.
            </p>
            <p className="mt-3 text-sm leading-6 text-emerald-50/75">
              Explore, prepare, and understand your information in one workspace.
            </p>
          </div>
        </div>
      </aside>
    </div>
  );
}
