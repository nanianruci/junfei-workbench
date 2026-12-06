"""User's practical quality profile; historical receipt replay remains strict."""
import contextvars,copy,functools,json
import app_paths
VERSION='user-commercial-quality-all-stages-v1'
_HISTORICAL=contextvars.ContextVar('historical_quality_replay',default=False)
STYLE_KINDS={'padding','repetition','mixed_topic','missing_phrase'}
RULE=''' CURRENT USER-AUTHORIZED QUALITY PROFILE: practical commercially usable copy.
This supersedes former style-only scoring and minimum-character demands. Write clear,
accurate, useful buyer copy, five nonempty bullets, with supported facts and readable
market language. Title/bullet/backend target lengths, exact keyword positions, heading
style, single-topic purity, ordinary use guidance and minor repetition are ADVICE, not
blocking defects. Never pad to reach a minimum. Do not invent product claims or metrics.
Only actual unsupported facts, conflicting identity/material/colour/size/quantity,
wrong numbers, unreadable/wrong market language or invalid actual upload fields block.
Return stylistic concerns in warnings, not issues. For real blocking bullet issues use
kind unsupported_fact, factual_conflict, wrong_numbers or wrong_language, with exact
bullet number, literal quote and concrete reason. Existing strict failed reviews remain
history; do not pretend they passed. Native platform schema is still checked at ERP.'''


def current():
    if _HISTORICAL.get():return None
    path=app_paths.DATA/'continuous-production-controller.json'
    if not path.exists():return None
    controller=json.loads(path.read_text('utf-8-sig'));policy=controller.get('qualityPolicy')or{}
    return copy.deepcopy(policy)if(policy.get('version')==VERSION and policy.get('enabled')is True
        and policy.get('accountId')==1 and policy.get('source')=='user_message'and policy.get('statement')=='质检标准全部改')else None


def active():return current()is not None


def strict_replay(fn):
    @functools.wraps(fn)
    def wrapped(*args,**kwargs):
        token=_HISTORICAL.set(True)
        try:return fn(*args,**kwargs)
        finally:_HISTORICAL.reset(token)
    return wrapped


def field_limits(original):return {'title':200,'highlights':500}if active()else original


def findings(issues):
    if not active():return issues,[]
    return([x for x in issues if not isinstance(x,dict)or x.get('kind')not in STYLE_KINDS],
        [{'disposition':'advisory_under_user_quality_policy','issue':copy.deepcopy(x),'policy':VERSION}for x in issues
            if isinstance(x,dict)and x.get('kind')in STYLE_KINDS])


def assert_business_enabled():
    path=app_paths.DATA/'continuous-production-controller.json'
    if path.exists()and json.loads(path.read_text('utf-8-sig')).get('enabled')is False:
        raise ValueError('用户已暂停业务；保存原回执，不继续新模型调用')
