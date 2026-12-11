import { StrictMode } from "react";
import { createRoot } from "react-dom/client";
import { BrowserRouter, Route, Routes } from "react-router-dom";
import "@fontsource-variable/archivo/wdth.css";
import "./styles.css";
import { AppStateProvider } from "./lib/appState";
import { Shell } from "./components/Shell";
import { ForYou } from "./pages/ForYou";
import { Saved } from "./pages/Saved";
import { JobDetail } from "./pages/JobDetail";
import { Documents } from "./pages/Documents";
import { NotFound } from "./pages/NotFound";

createRoot(document.getElementById("root")!).render(
  <StrictMode>
    <BrowserRouter>
      <AppStateProvider>
        <Routes>
          <Route element={<Shell />}>
            <Route index element={<ForYou />} />
            <Route path="gemerkt" element={<Saved />} />
            <Route path="stelle/:id" element={<JobDetail />} />
            <Route path="dokumente" element={<Documents />} />
            <Route path="*" element={<NotFound />} />
          </Route>
        </Routes>
      </AppStateProvider>
    </BrowserRouter>
  </StrictMode>,
);
