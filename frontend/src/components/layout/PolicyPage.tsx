import Link from 'next/link';
import { redirect } from 'next/navigation';
export function PolicyPage({kind}:{kind:'terms'|'privacy'}){
  const target=kind==='terms'?process.env.PUBLIC_TERMS_URL:process.env.PUBLIC_PRIVACY_URL;
  if(target){
    const url=new URL(target);
    if(url.protocol==='https:')redirect(url.toString());
  }
  return <main dir="rtl" className="mx-auto max-w-2xl p-8 space-y-5">
    <h1 className="text-3xl font-bold">{kind==='terms'?'شرایط استفاده':'حریم خصوصی'}</h1>
    <p>متن رسمی این صفحه برای نسخه عمومی هنوز منتشر نشده است.</p>
    <Link className="text-primary" href="/">بازگشت به صفحه اصلی</Link>
  </main>;
}
