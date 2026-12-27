import { BrowserRouter, Link, Route, Routes } from 'react-router-dom';
import { AppProvider, useApp } from './context/AppContext';
import { Navbar } from './components/Navbar';
import { AuthModal } from './components/AuthModal';
import { CartDrawer } from './components/CartDrawer';
import { Footer } from './components/Footer';
import { HomePage } from './pages/HomePage';
import { DiscoverPage } from './pages/DiscoverPage';
import { MenuPage } from './pages/MenuPage';
import { DishesPage } from './pages/DishesPage';
import { GeniePage } from './pages/GeniePage';
import { OrdersPage } from './pages/OrdersPage';

function ToastShelf() {
  const { toasts } = useApp();
  if (!toasts.length) return null;
  return (
    <div className="fixed bottom-5 right-5 z-[60] flex flex-col gap-2">
      {toasts.map((t) => (
        <div
          key={t.id}
          className={`rounded-2xl px-4 py-2.5 text-xs font-semibold shadow-editorial border ${
            t.tone === 'success'
              ? 'bg-cardamom text-cream border-cardamom'
              : t.tone === 'error'
                ? 'bg-red-700 text-cream border-red-800'
                : t.tone === 'warning'
                  ? 'bg-amber-100 text-amber-950 border-amber-300'
                  : 'bg-ink text-cream border-ink'
          }`}
        >
          {t.message}
        </div>
      ))}
    </div>
  );
}

function Shell() {
  return (
    <div className="flex min-h-screen flex-col bg-cream text-ink">
      <Navbar />
      <main className="flex-1">
        <Routes>
          <Route path="/" element={<HomePage />} />
          <Route path="/discover" element={<DiscoverPage />} />
          <Route path="/restaurants/:id" element={<MenuPage />} />
          <Route path="/dishes" element={<DishesPage />} />
          <Route path="/genie" element={<GeniePage />} />
          <Route path="/orders" element={<OrdersPage />} />
          <Route
            path="*"
            element={
              <div className="mx-auto max-w-2xl px-4 py-20 text-center">
                <h1 className="font-display text-3xl font-semibold text-ink">Page not found</h1>
                <p className="mt-2 text-sm text-muted">The page you requested does not exist.</p>
                <Link
                  to="/"
                  className="mt-5 inline-block rounded-full bg-terracotta px-6 py-2.5 text-sm font-semibold text-cream"
                >
                  Back to Home
                </Link>
              </div>
            }
          />
        </Routes>
      </main>
      <Footer />
      <AuthModal />
      <CartDrawer />
      <ToastShelf />
    </div>
  );
}

export default function App() {
  return (
    <BrowserRouter>
      <AppProvider>
        <Shell />
      </AppProvider>
    </BrowserRouter>
  );
}
