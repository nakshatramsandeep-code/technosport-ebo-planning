import './globals.css';
import { Manrope } from 'next/font/google';
import Shell from '../components/Shell';
const font = Manrope({ subsets: ['latin'], display: 'swap' });
export const metadata = { title: 'TechnoSport: EBO supply and demand planning', description: 'Prototype dashboard (precomputed results)' };
export default function RootLayout({ children }) { return <html lang="en" className={font.className}><body><Shell>{children}</Shell></body></html>; }
