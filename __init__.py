#Kage
# Log manager
# Overall : GOOD
# Todo:
# [x] Logging function
# [x]  - debugging mode
# [x]  - others

import os
import sys
import pprint
import inspect
from datetime import datetime

#Global Environment
indent_step = 3
work_dir=os.path.dirname(os.path.realpath(__file__))
APP_LOG_FILE = "/tmp/kLog.log"
DEBUG_LOG_FILE="/tmp/.kLog.dbg"
INTRO_TIME_FORMAT="%Y-%m-%d %H:%M:%S"

try:
    #If it use GlobalEnv module then update from the GlobalEnv
    from GlobalEnv import Environment
    env_global=Environment(name='__Global__')
    work_dir=env_global.get('work_dir',work_dir)
    APP_LOG_FILE = env_global.get('std_logout_file',env_global.get('STD_LOGOUT_FILE',env_global.get('APP_LOG_FILE',APP_LOG_FILE)))
    DEBUG_LOG_FILE = env_global.get('dbg_logout_file',env_global.get('DBG_LOGOUT_FILE',env_global.get('DEBUG_LOG_FILE',DEBUG_LOG_FILE)))
    INTRO_TIME_FORMAT = env_global.get('INTRO_TIME_FORMAT',INTRO_TIME_FORMAT)
except:
    env_global={}

#For WEB/StandAlone
def LOG_FILEPATH():
    if work_dir:
        if not os.path.isdir(work_dir):
            if os.system(f"mkdir -p {work_dir}") != 0:
                #Can not make a work dir then
                return APP_LOG_FILE
        return os.path.join(work_dir,os.path.basename(APP_LOG_FILE))
    return APP_LOG_FILE

#For WEB/StandAlone
def DBG_FILEPATH():
    if work_dir:
        if not os.path.isdir(work_dir):
            if os.system(f"mkdir -p {work_dir}") != 0:
                #Can not make a work dir then
                return DEBUG_LOG_FILE
        return os.path.join(work_dir,os.path.basename(DEBUG_LOG_FILE))
    return DEBUG_LOG_FILE

def AddLogsAtReportData(msg,no_report=False):
    if not no_report:
        logs_a=env_global.get('logs',[])
        logs_a.append(msg)
        env_global['logs']=logs_a

#Status
_last_direct_console = False
_last_direct_debug = False


def _ensure_newline_console():
    global _last_direct_console
    if _last_direct_console:
        print()
        _last_direct_console = False


def _ensure_newline_file(f,end='\n'):
    global _last_direct_debug
    if _last_direct_debug:
        f.write(end)
        _last_direct_debug = False


def _intro_prefix(no_intro,direct=False):
    if no_intro is True or direct is True:
        return ""
    #ts = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    ts = datetime.now().strftime(INTRO_TIME_FORMAT)
    intro = f"[{ts}]"
    if no_intro is None:
        return " " * len(intro)
    return intro

def _get_debug_frames(max_depth=5):
    stack = inspect.stack()
    frames = stack[2:2 + max_depth]
    return list(reversed(frames))  # out -> in


def _format_debug_header(frames, no_intro,direct=False):
    intro = _intro_prefix(no_intro,direct)
    intro_len=len(intro)
    lines = []
    if direct: no_intro=True

    if intro_len:
        lines.append(intro)
    #no_intro then '', no_intro is None: '     '
    if no_intro in [True,None]:
        return lines

    indent_init=" " * intro_len
    for idx, frame in enumerate(frames):
        func = frame.function
        file = os.path.basename(frame.filename)
        line = frame.lineno
        if idx == 0 and len(lines):
            lines[0] = lines[0] + f" -> {func}():{file}:{line}"
        else:
            indent = indent_init + " " * (indent_step * idx)
            lines.append(f"{indent}-> {func}():{file}:{line}")

    return lines

def LOGMSG(*inputs, mode='a', no_intro=False, direct=False,flush=False, end='\n', no_report=False, **dumy):
    """
    flush : remove report log data in global environment (env_global['logs'])
    no_report:
       False: log logging at file and logging at report data in env_global['logs']
       True : log logging at file but not logging at report data
    mode:
      'd' : debug only
      's' : screen + debug
      'a' : default: screen + log + debug
    no_intro: 
      False: intro (date time)
      None : just jump to intro space
      True : no intro
    direct :
      True : no end symbol
      False: use end symbol
    dumy for OLD kLog format (just dumy data)
    """
    #If use other log function then use the other log function. But now it comment out
    #log=env_global.get('log')
    #if log and log.__name__ != 'LOGMSG':
    #    return log(*inputs,**dumy)

    if flush:
        #remove report log data. and return the data before remove data
        logs_a=env_global.get('logs',[])
        output=end.join(logs_a)
        env_global['logs']=[]
        return output

    global _last_direct_console, _last_direct_debug

    message = ''
    inputs_len=len(inputs)
    if inputs_len > 1:
        for i in inputs:
            if isinstance(i,(tuple,list,dict)):
                message = message + end+f'{pprint.pformat(i)}'+end
            else:
                message = message + f' {str(i)}'
    elif inputs_len == 1:
        if isinstance(inputs[0],(tuple,list,dict)):
            message = f'{pprint.pformat(inputs[0])}'
        else:
            message = f'{inputs[0]}'

    #intro = _intro_prefix(no_intro)

    # =========================
    # Alwasy Debug 
    # =========================
    frames = _get_debug_frames()
    header_lines = _format_debug_header(frames, no_intro, direct)

    intro = _intro_prefix(no_intro,direct)
    if no_intro is True:
        msg_indent = ""
    else:
        msg_indent = " " * (len(intro) + indent_step * len(frames))

    # debug.log (always)
    with open(DBG_FILEPATH(), "a", encoding="utf-8") as df:
        if direct:
            if not _last_direct_debug:
                for line in header_lines:
                    df.write(line + end)
                df.write(msg_indent)
            df.write(message)
            _last_direct_debug = True
        else:
            _ensure_newline_file(df,end)
            if no_intro is False: #no_intro = None then ignore tree of call
                for line in header_lines:
                    df.write(line + end)
            message_a=message.split(end)
            for msg in message_a[:-1]: #print until before last data
                df.write(f"{msg_indent}{msg}"+end)
            df.write(f"{msg_indent}{message_a[-1]}{end}") #last data will follow end for end
            if not end:
                _last_direct_debug = True
            else:
                _last_direct_debug = False #default
    if mode == 'd': #if debug mode only then no more print
        return

    # =========================
    # Logging message
    # =========================
    line = f"{intro} {message}".rstrip() if intro else message

    #If not debug only
    # ---- normal.log (mode='a') ----
    # Not debug then logging to file (a,f)
    if "s" not in mode: #Not Screen only
        with open(LOG_FILEPATH(), "a", encoding="utf-8") as nf:
            if direct:
                AddLogsAtReportData(message,no_report)
                nf.write(message)
            else:
                AddLogsAtReportData(line + end,no_report)
                nf.write(line + end)

    # ---- screen ----
    if "f" not in mode: #Not File only
        if direct:
            sys.stdout.write(message)
            sys.stdout.flush()
            _last_direct_console = True
        else:
            _ensure_newline_console()
            sys.stdout.write(f'{line}{end}')
            sys.stdout.flush()
            if not end:
                _last_direct_console = True
            else:
                _last_direct_console = False #default
