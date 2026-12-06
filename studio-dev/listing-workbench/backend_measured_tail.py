"""Fill the existing minimum only from ordered fact-supported measured tokens."""
import hashlib,re
STOP={'for','and','with','the','a','an','to','of','in','on','by'}
def complete(current,candidates,minimum,maximum,max_bytes):
 before=current;added=[];seen=set(current.casefold().split())
 if len(current)<minimum:
  for token in candidates:
   if not isinstance(token,str)or not re.fullmatch(r'[^\W_]{2,}',token)or token.casefold()in seen|STOP:continue
   proposal=current+' '+token
   if len(proposal)>maximum or len(proposal.encode('utf8'))>max_bytes:continue
   current=proposal;seen.add(token.casefold());added.append(token)
   if len(current)>=minimum:break
 return current,{'source':'ordered_fact_supported_selected_measured_keywords','addedTokens':added,'beforeCharacters':len(before),'afterCharacters':len(current),'beforeSha256':hashlib.sha256(before.encode()).hexdigest(),'afterSha256':hashlib.sha256(current.encode()).hexdigest(),'newModelCalls':0,'minimumChanged':False,'byteLimitChanged':False}
