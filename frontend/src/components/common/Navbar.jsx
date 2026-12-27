import { useState } from 'react';
import { AnimatePresence, motion } from 'framer-motion';
import { Menu, X } from 'lucide-react';
import { Link, NavLink } from 'react-router-dom';
import { Button } from '@/components/ui/button';
import { cn } from '@/lib/utils';
import { Logo } from './Logo';
import { NAV_LINKS } from './navLinks';
import { PageContainer } from './PageContainer';
import { ThemeToggle } from './ThemeToggle';

const linkStyle = ({ isActive }) =>
  cn('rounded-lg px-3 py-2.5 font-medium transition-colors hover:text-primary-text', isActive ? 'text-primary-text' : 'text-foreground');

export function Navbar() {
  const [open, setOpen] = useState(false);
  const close = () => setOpen(false);

  return (
    <header className="sticky top-0 z-40 border-b bg-background/92 backdrop-blur-md print:hidden" onKeyDown={(e) => e.key === 'Escape' && close()}>
      <PageContainer className="flex h-17 items-center gap-2">
        <Link to="/" onClick={close} aria-label="TripMind AI, home" className="mr-auto rounded-lg"><Logo /></Link>
        <nav aria-label="Main" className="hidden items-center lg:flex">
          {NAV_LINKS.map((link) => <NavLink key={link.to} to={link.to} end={link.to === '/'} className={linkStyle}>{link.label}</NavLink>)}
        </nav>
        <ThemeToggle />
        <Button asChild className="hidden sm:inline-flex"><Link to="/plan">Plan My Trip</Link></Button>
        <Button
          variant="ghost" size="icon" className="lg:hidden" aria-expanded={open} aria-controls="mobile-menu"
          aria-label={open ? 'Close menu' : 'Open menu'} onClick={() => setOpen(!open)}
        >
          {open ? <X aria-hidden /> : <Menu aria-hidden />}
        </Button>
      </PageContainer>
      <AnimatePresence>
        {open && (
          <motion.nav
            id="mobile-menu" aria-label="Mobile" className="overflow-hidden border-t bg-background lg:hidden"
            initial={{ height: 0 }} animate={{ height: 'auto' }} exit={{ height: 0 }} transition={{ duration: 0.2 }}
          >
            <PageContainer className="flex flex-col py-3">
              {NAV_LINKS.map((link) => (
                <NavLink key={link.to} to={link.to} end={link.to === '/'} className={linkStyle} onClick={close}>{link.label}</NavLink>
              ))}
              <Button asChild className="mt-3 sm:hidden"><Link to="/plan" onClick={close}>Plan My Trip</Link></Button>
            </PageContainer>
          </motion.nav>
        )}
      </AnimatePresence>
    </header>
  );
}
