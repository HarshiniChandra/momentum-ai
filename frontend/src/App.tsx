import { useEffect, useState } from "react";
import { useApi, type Habit, type Profile, type TodayData } from "./api";
import { Loading } from "./components/Loading";
import { Calendar } from "./pages/Calendar";
import { Onboarding } from "./pages/Onboarding";
import { Settings } from "./pages/Settings";
import { Today } from "./pages/Today";
import { Weekly } from "./pages/Weekly";

const PAGES = ["Today", "Week", "Calendar", "Settings"] as const;

function CalendarPage() {
  const { data, error, reload } = useApi<TodayData>("/today");
  if (!data) return <Loading error={error} retry={reload} />;
  return <Calendar month={data.date.slice(0, 7)} />;
}

export function App() {
  const profile = useApi<Profile | null>("/profile");
  const habits = useApi<Habit[]>("/habits");
  const [page, setPage] = useState<(typeof PAGES)[number]>("Today");
  const [theme, setTheme] = useState(() => localStorage.getItem("theme")
    ?? (matchMedia("(prefers-color-scheme: dark)").matches ? "dark" : "light"));
  useEffect(() => {
    document.documentElement.dataset.theme = theme;
    localStorage.setItem("theme", theme);
  }, [theme]);

  const reload = () => { void profile.reload(); void habits.reload(); };
  let body;
  if (profile.data === undefined || !habits.data) {
    body = <Loading error={profile.error ?? habits.error} retry={reload} />;
  } else if (!profile.data || habits.data.length === 0) {
    body = <Onboarding hasProfile={!!profile.data} onProfileSaved={profile.reload}
                       onDone={reload} />;
  } else {
    body = {
      Today: <Today />,
      Week: <Weekly />,
      Calendar: <CalendarPage />,
      Settings: <Settings onReset={() => { setPage("Today"); reload(); }} />,
    }[page];
  }

  return (
    <>
      <header>
        <span className="brand">Momentum</span>
        <button onClick={() => setTheme(theme === "dark" ? "light" : "dark")}>
          {theme === "dark" ? "Light mode" : "Dark mode"}
        </button>
      </header>
      <main>{body}</main>
      <nav aria-label="Main">
        {PAGES.map((p) => (
          <button key={p} aria-current={p === page ? "page" : undefined} onClick={() => setPage(p)}>
            {p}
          </button>
        ))}
      </nav>
    </>
  );
}
