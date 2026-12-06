const form=document.querySelector("#searchForm");
const query=document.querySelector("#query");
const button=document.querySelector("#searchBtn");
const statusBox=document.querySelector("#status");
const resultsBox=document.querySelector("#results");
const count=document.querySelector("#count");

function status(message,error=false){statusBox.textContent=message;statusBox.className="status"+(error?" error":"");}
function render(items){
  resultsBox.replaceChildren();
  count.textContent=items.length?`${items.length} نتیجه`:"";
  for(const item of items){
    const card=document.createElement("article");card.className="item";
    let icon;
    if(item.icon){
      icon=document.createElement("img");icon.className="icon";icon.src=item.icon;icon.alt="آیکون برنامه (برای نمایش کلیک کنید)";icon.loading="lazy";
      icon.addEventListener("click",()=>icon.classList.toggle("revealed"));
      icon.addEventListener("error",()=>{icon.replaceWith(makePlaceholder());});
    }else icon=makePlaceholder();
    const info=document.createElement("div");info.className="item-info";
    const title=document.createElement("div");title.className="item-title";title.textContent=item.title;
    const link=document.createElement("a");link.className="item-link";link.href=item.url;link.target="_blank";link.rel="noopener noreferrer";link.textContent="مشاهده صفحه در APKPure ↗";
    info.append(title,link);card.append(icon,info);resultsBox.append(card);
  }
  status(items.length?"نتایج دریافت شد. برای جزئیات و دریافت، صفحه برنامه را در APKPure باز کن.":"نتیجه قابل‌نمایشی پیدا نشد.");
}
function makePlaceholder(){const el=document.createElement("div");el.className="icon noicon";el.textContent="APK";return el;}

form.addEventListener("submit",async e=>{
  e.preventDefault();const q=query.value.trim();if(!q)return;
  button.disabled=true;button.textContent="در حال جست‌وجو…";resultsBox.replaceChildren();count.textContent="";status("در حال ارتباط با APKPure…");
  try{
    const response=await fetch(`/api/search?q=${encodeURIComponent(q)}`);
    const data=await response.json();
    if(!data.ok){
      status(data.error||"جست‌وجو ناموفق بود.",true);
      if(data.search_url){const a=document.createElement("a");a.href=data.search_url;a.target="_blank";a.rel="noopener noreferrer";a.textContent="باز کردن جست‌وجوی مستقیم APKPure";a.className="item-link";statusBox.append(" ");statusBox.append(a);}
    }else render(data.results||[]);
  }catch(err){status("ارتباط با سرور برقرار نشد. بعداً دوباره امتحان کن.",true);}
  finally{button.disabled=false;button.textContent="جست‌وجو";}
});
if("serviceWorker" in navigator){window.addEventListener("load",()=>navigator.serviceWorker.register("/sw.js").catch(()=>{}));}
