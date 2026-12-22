import type {SceneItem} from './types';

// Strip production slates at the display boundary. Preserve spoken words and market data.
export function cleanCopy(raw = ''): string {
  return raw.trim().replace(/^(?:(?:part|scene|shot|step|chapter|frame)\s*(?:#?\d+|one|two|three|four|five|six|seven|eight|nine|ten)|\[?\d{1,2}:\d{2}(?:[.:]\d{2})?(?:\s*[-–]\s*\d{1,2}:\d{2})?\]?|(?:hook|outro|intro|voiceover|b-roll|visual|script|cta))(?=\s*[-:|–—]|$)\s*[-:|–—]?\s*/i,'')
    .replace(/^(?:THE HOOK|THE TURN|END FRAME|EDITED BY STUDIO|AI GENERATED|THE TAKEAWAY|THE PAYOFF|THE SETUP)$/i,'');
}

export function screenScene(scene:SceneItem):SceneItem {
  const headline=cleanCopy(scene.headline);
  const subline=cleanCopy(scene.subline);
  const used=new Set([headline.toLowerCase(),subline.toLowerCase()]);
  return {...scene,headline,subline:headline.toLowerCase()===subline.toLowerCase()?'':subline,
    kicker:cleanCopy(scene.kicker),bullets:scene.bullets?.map(cleanCopy).filter(x=>{
      const key=x.toLowerCase();
      if(!x || used.has(key)) return false;
      used.add(key);
      return true;
    })};
}

export function accent(title:string, scenes:SceneItem[], fallback:string){
  const subject=[title,...scenes.map(x=>x.headline)].join(' ');
  if (/\b(f1|formula (?:1|one)|pit stop|tyres?|motorsport)\b/i.test(subject)) return '#FF563D';
  if (/\b(gold|xauusd|bullion)\b/i.test(subject)) return '#F4BC57';
  if (/\b(agriculture|plants?|forest|nature)\b/i.test(subject)) return '#96CE85';
  return fallback;
}
