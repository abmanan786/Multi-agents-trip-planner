import { Link } from 'react-router-dom';
import { BackendStatus } from './BackendStatus';
import { Logo } from './Logo';
import { NAV_LINKS } from './navLinks';
import { PageContainer } from './PageContainer';

export function Footer() {
  return (
    <footer className="mt-20 border-t bg-card print:hidden">
      <PageContainer className="grid gap-10 py-12 md:grid-cols-[2fr_1fr_1.4fr]">
        <div className="max-w-sm">
          <Logo />
          <p className="mt-4 text-muted-foreground">Five AI agents plan your trip in Pakistan: transport, hotel, activities, weather and budget.</p>
        </div>
        <nav aria-label="Footer">
          <h2 className="font-bold">Pages</h2>
          <ul className="mt-2">
            {NAV_LINKS.map((link) => (
              <li key={link.to}><Link to={link.to} className="inline-block py-1.5 text-muted-foreground hover:text-primary-text">{link.label}</Link></li>
            ))}
          </ul>
        </nav>
        <div>
          <h2 className="font-bold">Built with</h2>
          <p className="mt-3 text-muted-foreground">React, Vite and Tailwind CSS on the front. FastAPI, CrewAI and SQLite behind it.</p>
        </div>
      </PageContainer>
      <div className="border-t">
        <PageContainer className="flex flex-col gap-3 py-5 sm:flex-row sm:items-center sm:justify-between">
          <p className="text-sm text-muted-foreground">University project prototype. Sample data only, no bookings or payments.</p>
          <BackendStatus />
        </PageContainer>
      </div>
    </footer>
  );
}
