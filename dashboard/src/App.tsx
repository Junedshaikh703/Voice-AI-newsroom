import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { BrowserRouter, Route, Routes } from "react-router-dom";
import { Layout } from "./components/Layout";
import { CompaniesPage } from "./pages/CompaniesPage";
import { IntelligenceFeedPage } from "./pages/IntelligenceFeedPage";
import { OverviewPage } from "./pages/OverviewPage";
import { PipelineLabPage } from "./pages/PipelineLabPage";
import { ReportsPage } from "./pages/ReportsPage";
import { ReviewQueuePage } from "./pages/ReviewQueuePage";
import { SettingsPage } from "./pages/SettingsPage";
import { SourcesPage } from "./pages/SourcesPage";

const queryClient = new QueryClient();

export function AppRoutes() {
  return (
    <Routes>
      <Route element={<Layout />}>
        <Route path="/" element={<OverviewPage />} />
        <Route path="/feed" element={<IntelligenceFeedPage />} />
        <Route path="/companies" element={<CompaniesPage />} />
        <Route
          path="/technical"
          element={
            <IntelligenceFeedPage
              fixedEventType="technical"
              pageTitle="Technical Intelligence"
              pageDescription="Models, STT/TTS, speech-to-speech, real-time audio, APIs, SDKs, and open-source releases."
            />
          }
        />
        <Route
          path="/business"
          element={
            <IntelligenceFeedPage
              fixedEventType="business"
              pageTitle="Business Intelligence"
              pageDescription="Product launches, partnerships, pricing changes, compliance, and market expansion."
            />
          }
        />
        <Route path="/pipeline" element={<PipelineLabPage />} />
        <Route path="/reports" element={<ReportsPage />} />
        <Route path="/sources" element={<SourcesPage />} />
        <Route path="/review" element={<ReviewQueuePage />} />
        <Route path="/settings" element={<SettingsPage />} />
      </Route>
    </Routes>
  );
}

export function App() {
  return (
    <QueryClientProvider client={queryClient}>
      <BrowserRouter>
        <AppRoutes />
      </BrowserRouter>
    </QueryClientProvider>
  );
}

export default App;
