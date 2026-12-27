import { lazy, Suspense, useEffect } from 'react';
import { AnimatePresence, MotionConfig } from 'framer-motion';
import { BrowserRouter, Route, Routes, useLocation } from 'react-router-dom';
import { Toaster } from 'sonner';
import Lenis from 'lenis';
import 'lenis/dist/lenis.css';

import { MainLayout } from '@/components/layout/MainLayout';
import { ThemeProvider } from '@/context/ThemeContext';
import { TripProvider } from '@/context/TripContext';
import { useTheme } from '@/hooks/useTheme';
import Home from '@/pages/Home';

// ✨ New Amazing Components
import { ScrollProgress } from '@/components/ScrollProgress';
import { CustomCursor } from '@/components/CustomCursor';
import { TravelLoader } from '@/components/TravelLoader';
import { PageWrapper } from '@/components/PageWrapper';

// Other pages are downloaded when they are opened, so the home page starts quickly.
const PlanTrip = lazy(() => import('@/pages/PlanTrip'));
const TripResult = lazy(() => import('@/pages/TripResult'));
const MyTrips = lazy(() => import('@/pages/MyTrips'));
const HowItWorks = lazy(() => import('@/pages/HowItWorks'));
const NotFound = lazy(() => import('@/pages/NotFound'));

function Notifications() {
  return <Toaster theme={useTheme().theme} position="bottom-right" richColors closeButton className="print:hidden" />;
}

// ✨ Route change par page wapas top se shuru ho
function ScrollToTop() {
  const { pathname } = useLocation();
  useEffect(() => {
    window.scrollTo(0, 0);
  }, [pathname]);
  return null;
}

// ✨ Page Transitions ke liye Routes wrapper
function AnimatedRoutes() {
  const location = useLocation();

  return (
    <AnimatePresence mode="wait">
      <Routes location={location} key={location.pathname}>
        <Route element={<MainLayout />}>
          <Route index element={<PageWrapper><Home /></PageWrapper>} />
          <Route path="plan" element={<PageWrapper><PlanTrip /></PageWrapper>} />
          <Route path="trip/:planId" element={<PageWrapper><TripResult /></PageWrapper>} />
          <Route path="my-trips" element={<PageWrapper><MyTrips /></PageWrapper>} />
          <Route path="how-it-works" element={<PageWrapper><HowItWorks /></PageWrapper>} />
          <Route path="*" element={<PageWrapper><NotFound /></PageWrapper>} />
        </Route>
      </Routes>
    </AnimatePresence>
  );
}

export default function App() {
  // --- Smooth Scroll (Lenis) Setup ---
  useEffect(() => {
    const lenis = new Lenis({
      duration: 1.2,
      easing: (t) => Math.min(1, 1.001 - Math.pow(2, -10 * t)),
      smoothWheel: true,
    });

    function raf(time) {
      lenis.raf(time);
      requestAnimationFrame(raf);
    }

    const rafId = requestAnimationFrame(raf);

    return () => {
      cancelAnimationFrame(rafId);
      lenis.destroy();
    };
  }, []);
  // -----------------------------------

  return (
    <ThemeProvider>
      <TripProvider>
        <MotionConfig reducedMotion="user">
          <BrowserRouter>
            <ScrollToTop />
            <ScrollProgress />
            <CustomCursor />
            <Suspense fallback={<TravelLoader />}>
              <AnimatedRoutes />
            </Suspense>
          </BrowserRouter>
          <Notifications />
        </MotionConfig>
      </TripProvider>
    </ThemeProvider>
  );
}