'use client';
import {useTheme} from 'next-themes';
import {Sun, Moon, Monitor} from 'lucide-react';
import {Button} from '@/components/ui/button';
import {DropdownMenu, DropdownMenuTrigger, DropdownMenuContent, DropdownMenuRadioGroup, DropdownMenuRadioItem} from '@/components/ui/dropdown-menu';
export function ThemeToggle(){const {theme,setTheme}=useTheme();return <DropdownMenu><DropdownMenuTrigger asChild><Button variant="outline" size="icon" aria-label="Change color theme"><Sun className="h-4 w-4 dark:hidden"/><Moon className="hidden h-4 w-4 dark:block"/></Button></DropdownMenuTrigger><DropdownMenuContent align="end"><DropdownMenuRadioGroup value={theme||'system'} onValueChange={setTheme}><DropdownMenuRadioItem value="light"><Sun className="mr-2 h-4 w-4"/>Light</DropdownMenuRadioItem><DropdownMenuRadioItem value="dark"><Moon className="mr-2 h-4 w-4"/>Dark</DropdownMenuRadioItem><DropdownMenuRadioItem value="system"><Monitor className="mr-2 h-4 w-4"/>System</DropdownMenuRadioItem></DropdownMenuRadioGroup></DropdownMenuContent></DropdownMenu>}
