import { Route, Routes } from "react-router-dom";
import { Layout } from "./components/Layout";
import { ProtectedRoute } from "./components/ProtectedRoute";
import { AccountPage } from "./pages/AccountPage";
import { ArticlePage } from "./pages/ArticlePage";
import { LoginPage, RegisterPage } from "./pages/AuthPages";
import { ChatPage } from "./pages/ChatPage";
import { HomePage } from "./pages/HomePage";
import { NewsPage } from "./pages/NewsPage";
import { AdminIngestionPage } from "./pages/admin/AdminIngestionPage";
import { AdminLayout } from "./pages/admin/AdminLayout";
import { AdminNewsPage } from "./pages/admin/AdminNewsPage";
import { AdminOverviewPage } from "./pages/admin/AdminOverviewPage";
import { AdminSourcesPage } from "./pages/admin/AdminSourcesPage";

export default function App() {
  return (
    <Layout>
      <Routes>
        <Route path="/" element={<HomePage />} />
        <Route path="/news" element={<NewsPage />} />
        <Route path="/news/:id" element={<ArticlePage />} />
        <Route path="/login" element={<LoginPage />} />
        <Route path="/register" element={<RegisterPage />} />
        <Route
          path="/account"
          element={
            <ProtectedRoute>
              <AccountPage />
            </ProtectedRoute>
          }
        />
        <Route
          path="/chat"
          element={
            <ProtectedRoute>
              <ChatPage />
            </ProtectedRoute>
          }
        />
        <Route
          path="/admin"
          element={
            <ProtectedRoute admin>
              <AdminLayout />
            </ProtectedRoute>
          }
        >
          <Route index element={<AdminOverviewPage />} />
          <Route path="news" element={<AdminNewsPage />} />
          <Route path="sources" element={<AdminSourcesPage />} />
          <Route path="ingestion" element={<AdminIngestionPage />} />
        </Route>
        <Route
          path="*"
          element={
            <section className="container-page py-20 text-center">
              <h1 className="font-editorial text-5xl font-bold">
                Page not found
              </h1>
            </section>
          }
        />
      </Routes>
    </Layout>
  );
}
