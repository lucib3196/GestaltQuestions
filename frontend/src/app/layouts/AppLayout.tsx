import { Outlet } from "react-router-dom";

import navigationItems from "../navigation";
import NavBar from "../navigation/NavBar";

export default function AppLayout() {
  return (
    <div className="min-h-screen bg-bg text-text">
      <NavBar items={navigationItems} />

      <main className="w-full px-4 py-6 ">
        <Outlet />
      </main>
    </div>
  );
}
