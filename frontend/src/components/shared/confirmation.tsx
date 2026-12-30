import {createContext,useContext,useRef,useState,type ReactNode} from 'react';
import {AlertDialog,AlertDialogContent,AlertDialogHeader,AlertDialogTitle,AlertDialogDescription,AlertDialogFooter,AlertDialogCancel,AlertDialogAction} from '@/components/ui/alert-dialog';
const ConfirmationContext=createContext<(message:string)=>Promise<boolean>>(async()=>false);
export function ConfirmationProvider({children}:{children:ReactNode}){
  const [message,setMessage]=useState('');const pending=useRef<((result:boolean)=>void)|null>(null);
  function confirm(text:string){return new Promise<boolean>(resolve=>{if(pending.current){resolve(false);return}pending.current=resolve;setMessage(text)})}
  function settle(result:boolean){const resolve=pending.current;pending.current=null;setMessage('');resolve?.(result)}
  return <ConfirmationContext.Provider value={confirm}>{children}<AlertDialog open={!!message} onOpenChange={open=>{if(!open)settle(false)}}><AlertDialogContent><AlertDialogHeader><AlertDialogTitle>Are you sure?</AlertDialogTitle><AlertDialogDescription>{message}</AlertDialogDescription></AlertDialogHeader><AlertDialogFooter><AlertDialogCancel onClick={()=>settle(false)}>Cancel</AlertDialogCancel><AlertDialogAction onClick={()=>settle(true)}>Continue</AlertDialogAction></AlertDialogFooter></AlertDialogContent></AlertDialog></ConfirmationContext.Provider>;
}
export function useConfirmation(){return useContext(ConfirmationContext)}
