import './globals.css';
import Shell from '../components/Shell';
export const metadata = { title: 'TechnoSport: EBO supply and demand planning', description: 'Prototype dashboard (precomputed results)' };
export default function RootLayout({ children }) { return <html lang="en"><body><Shell>{children}</Shell></body></html>; }
