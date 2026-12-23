#!/usr/bin/env python3
"""Non-destructive legacy MMW Connect Kit. Python 3.11+."""
import argparse, getpass, json, os, stat, sys
from pathlib import Path
from urllib.parse import urlsplit
from urllib.request import Request, build_opener, HTTPRedirectHandler
try:
    import tomllib
except ImportError:
    print("MMW legacy kit requires Python 3.11+; use the current setup guide instead.", file=sys.stderr)
    raise SystemExit(2)

OFFICIAL={"https://mcp.mmwhub.tech/mcp","https://mcp.mmwhub.ru/mcp"}
BEGIN="# BEGIN MMW CONNECT KIT (managed)"
END="# END MMW CONNECT KIT (managed)"
CLIENTS=("codex","cursor","vscode","windsurf","claude","gemini","generic","all")

class KitError(Exception): pass

def endpoint_value(s):
    try:
        p=urlsplit(s)
        if p.scheme!="https" or not p.hostname or p.username or p.password or p.query or p.fragment or any(ord(c)<33 for c in s):
            raise ValueError()
    except ValueError:
        raise KitError("Endpoint must be an HTTPS URL without user info, query or fragment.") from None
    return s

def safe_path(p):
    for parent in (p,*p.parents):
        if parent.is_symlink() or getattr(parent,"is_junction",lambda:False)():
            raise KitError("Refusing symlink/junction in Codex config path; use manual setup.")
    if p.exists() and not p.is_file():
        raise KitError("Codex config is not a regular file; use manual setup.")

def read_config(p):
    safe_path(p)
    try:fd=open_parent(p,create=False)
    except FileNotFoundError:return None,None
    try:return target_snapshot(fd,p.name)
    finally:os.close(fd)

def parsed(data):
    try: return tomllib.loads((data or b"").decode("utf-8"))
    except (UnicodeError,tomllib.TOMLDecodeError):
        raise KitError("Existing Codex config is not valid UTF-8 TOML; unchanged.") from None

def block(endpoint,nl):
    return nl + nl.join([BEGIN.encode(),b"[mcp_servers.mmw]",("url = "+json.dumps(endpoint,ensure_ascii=True)).encode(),b'bearer_token_env_var = "MMW_CREDENTIAL"',END.encode(),b""])

def managed(data, tree):
    if data is None: return None
    start=BEGIN.encode(); end=END.encode()
    servers=tree.get("mcp_servers",{})
    if not isinstance(servers,dict): raise KitError("Existing mcp_servers is not a TOML table.")
    mmw=servers.get("mmw")
    marker_present=start in data or end in data
    if not marker_present:
        if "mmw" in servers: raise KitError("Existing MMW entry is not owned by this kit; unchanged. Use manual setup.")
        return None
    if data.count(start)!=1 or data.count(end)!=1 or not isinstance(mmw,dict) or set(mmw)!={"url","bearer_token_env_var"} or mmw.get("bearer_token_env_var")!="MMW_CREDENTIAL" or not isinstance(mmw.get("url"),str):
        raise KitError("Modified or ambiguous managed MMW block; unchanged.")
    ep=endpoint_value(mmw["url"])
    matches=[block(ep,nl) for nl in (b"\r\n",b"\n") if data.count(block(ep,nl))==1]
    if len(matches)!=1: raise KitError("Managed MMW block was edited; unchanged.")
    return matches[0]

def candidate(data,endpoint,uninstall):
    tree=parsed(data)
    if not isinstance(tree.get("mcp_servers",{}),dict):
        raise KitError("Existing mcp_servers is not a TOML table.")
    old=managed(data,tree)
    if uninstall:
        if old is None:return data
        out=data.replace(old,b"",1)
        if "mmw" in parsed(out).get("mcp_servers",{}):
            raise KitError("Uninstall could not isolate the MMW entry; unchanged.")
        return out
    raw=data or b""
    nl=b"\r\n" if b"\r\n" in raw and raw.replace(b"\r\n",b"").find(b"\n")<0 else b"\n"
    if old is not None:
        nl=b"\r\n" if old.startswith(b"\r\n") else b"\n"
        out=raw.replace(old,block(endpoint,nl),1)
    else: out=raw+block(endpoint,nl)
    expected=tree.copy()
    expected["mcp_servers"]={**tree.get("mcp_servers",{}),"mmw":{"url":endpoint,"bearer_token_env_var":"MMW_CREDENTIAL"}}
    if parsed(out)!=expected: raise KitError("Proposed config changes unrelated settings; unchanged.")
    return out

def fingerprint(st):
    return st.st_dev,st.st_ino,st.st_size,st.st_mtime_ns,st.st_uid,st.st_gid,stat.S_IMODE(st.st_mode)

def open_parent(path,create=True):
    # Traverse each directory through a no-follow descriptor, including newly
    # created components. A path swap cannot redirect a subsequent rename.
    absolute=path.absolute()
    if ".." in absolute.parts:raise KitError("Ambiguous Codex config path; use manual setup.")
    flags=os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW
    fd=os.open(absolute.anchor,flags)
    try:
        for part in absolute.parts[1:-1]:
            try:
                nxt=os.open(part,flags,dir_fd=fd)
            except FileNotFoundError:
                if not create:raise
                try:os.mkdir(part,0o700,dir_fd=fd)
                except FileExistsError:pass
                nxt=os.open(part,flags,dir_fd=fd)
            os.close(fd);fd=nxt
        return fd
    except BaseException:
        os.close(fd);raise

def target_snapshot(fd,name):
    try: h=os.open(name,os.O_RDONLY|os.O_NOFOLLOW,dir_fd=fd)
    except FileNotFoundError:return None,None
    try:
        st=os.fstat(h)
        if not stat.S_ISREG(st.st_mode) or st.st_size>2*1024*1024:raise KitError("Refusing non-regular or oversized Codex config.")
        if st.st_uid!=os.geteuid():raise KitError("Codex config has a different owner; unchanged.")
        if os.listxattr(h):raise KitError("Codex config has extended attributes/ACL; unchanged. Use manual setup.")
        chunks=[]
        while True:
            x=os.read(h,65536)
            if not x:break
            chunks.append(x)
            if sum(map(len,chunks))>2*1024*1024:raise KitError("Codex config grew while reading; unchanged.")
        if fingerprint(st)!=fingerprint(os.fstat(h)):raise KitError("Codex config changed while reading; unchanged.")
        return b"".join(chunks),st
    finally:os.close(h)

def write_candidate(path,before,st,after):
    if before==after:return False
    # POSIX descriptor/ownership/xattr checks have been validated on Linux.
    # Other systems are manual-only until their ACL preservation is proven.
    if not sys.platform.startswith("linux") or not hasattr(os,"listxattr"):
        raise KitError("Automatic config edits are currently Linux-only. Use the manual Codex guide on this system.")
    import fcntl, secrets
    safe_path(path)
    fd=open_parent(path)
    tmp=None
    try:
        # Cooperating instances serialize on the same directory inode.
        # External editors do not honor this lock; close them before changing config.
        fcntl.flock(fd,fcntl.LOCK_EX|fcntl.LOCK_NB)
        check,checkst=target_snapshot(fd,path.name)
        if check!=before or (st is not None and (checkst is None or fingerprint(st)!=fingerprint(checkst))):
            raise KitError("Codex config changed during setup; unchanged.")
        tmp=".mmw-connect-"+secrets.token_hex(16)
        f=os.open(tmp,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,0o600,dir_fd=fd)
        with os.fdopen(f,"wb") as out:
            out.write(after);out.flush()
            if st is not None:
                if os.fstat(out.fileno()).st_gid!=st.st_gid:os.fchown(out.fileno(),-1,st.st_gid)
                os.fchmod(out.fileno(),stat.S_IMODE(st.st_mode))
            os.fsync(out.fileno())
        # Last possible check. POSIX rename has no compare-and-swap for an
        # existing file; a non-cooperating editor can still race after this
        # check. The opened directory itself cannot be redirected by a swap.
        safe_path(path)
        mapped=path.parent.stat(follow_symlinks=False); opened=os.fstat(fd)
        if (mapped.st_dev,mapped.st_ino)!=(opened.st_dev,opened.st_ino):
            raise KitError("Codex directory changed during setup; unchanged.")
        check,checkst=target_snapshot(fd,path.name)
        if check!=before or (st is not None and (checkst is None or fingerprint(st)!=fingerprint(checkst))):
            raise KitError("Codex config changed during setup; unchanged.")
        if before is None:
            os.link(tmp,path.name,src_dir_fd=fd,dst_dir_fd=fd,follow_symlinks=False)
        else:
            os.replace(tmp,path.name,src_dir_fd=fd,dst_dir_fd=fd)
            tmp=None
        return True
    finally:
        if tmp is not None:
            try:os.unlink(tmp,dir_fd=fd)
            except FileNotFoundError:pass
        os.close(fd)

class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self,*args,**kwargs): return None

def verify(endpoint):
    if endpoint not in OFFICIAL:raise KitError("Legacy verify accepts only the official MMW HTTPS MCP endpoints; verify custom servers manually.")
    credential=os.environ.get("MMW_CREDENTIAL","")
    if not credential:
        if not sys.stdin.isatty():raise KitError("Set MMW_CREDENTIAL through a protected local mechanism before verifying.")
        credential=getpass.getpass("MMW credential: ")
    if not credential or any(ord(c)<33 or ord(c)>126 for c in credential):raise KitError("Invalid credential; no request made.")
    req=Request(endpoint,data=json.dumps({"jsonrpc":"2.0","id":1,"method":"initialize","params":{"protocolVersion":"2025-03-26","capabilities":{},"clientInfo":{"name":"mmw-connect-kit","version":"safe"}}}).encode(),headers={"Authorization":"Bearer "+credential,"Content-Type":"application/json","Accept":"application/json, text/event-stream"},method="POST")
    try:
        with build_opener(NoRedirect()).open(req,timeout=12) as res:
            ct=res.headers.get_content_type()
            if ct=="application/json":
                obj=json.loads(res.read(65537))
            elif ct=="text/event-stream":
                obj=None
                remaining=65536
                while remaining>0:
                    line=res.readline(remaining+1);remaining-=len(line)
                    if not line:break
                    if line.startswith(b"data:"):
                        candidate_obj=json.loads(line[5:].strip())
                        if candidate_obj.get("id")==1:
                            obj=candidate_obj;break
            else:obj=None
            if not isinstance(obj,dict) or obj.get("id")!=1 or "result" not in obj or "error" in obj:raise ValueError()
    except Exception:
        raise KitError("MCP initialize was not verified; no credential printed.") from None
    print("MCP initialize succeeded. This does not verify memory save/search.")

def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__,epilog="Current guides: https://docs.mmwhub.tech/clients/overview/ (RU: https://docs.mmwhub.ru/clients/overview/). This kit never stores or prints credentials.")
    p.add_argument("--client",choices=CLIENTS,required=True)
    p.add_argument("--endpoint",default=os.environ.get("MMW_ENDPOINT","https://mcp.mmwhub.tech/mcp"))
    p.add_argument("--workspace",default=os.environ.get("MMW_WORKSPACE","default"))
    p.add_argument("--dry-run",action="store_true")
    p.add_argument("--verify",action="store_true")
    p.add_argument("--uninstall",action="store_true")
    a=p.parse_args(argv)
    try:
        if a.workspace!="default":raise KitError("Workspace selection is not supported by this legacy kit; use the authorized project/client guide.")
        if a.verify and a.uninstall:raise KitError("Cannot verify and uninstall in one invocation.")
        ep=endpoint_value(a.endpoint)
        if a.client!="codex":
            print("No automatic configuration for this client in the safe legacy kit. Use its current official guide or mmw-agent.",file=sys.stderr)
            print("https://docs.mmwhub.tech/clients/overview/ | https://docs.mmwhub.ru/clients/overview/")
            if a.dry_run:print("Dry-run: no files written, no credentials read, no requests sent.")
            return 3
        if not sys.platform.startswith("linux") or not hasattr(os,"listxattr"):
            raise KitError("Automatic config edits are currently Linux-only. Use the manual Codex guide on this system.")
        d=Path(os.environ["CODEX_HOME"]) if os.environ.get("CODEX_HOME") else Path.home()/".codex"
        path=d/"config.toml"
        before,st=read_config(path)
        after=candidate(before,ep,a.uninstall)
        if a.dry_run:
            print("Dry-run: "+("managed MMW entry would change." if before!=after else "no managed change needed.")+" No files written, no credentials read, no requests sent.")
            return 0
        if a.verify:verify(ep)
        changed=write_candidate(path,before,st,after)
        if a.uninstall:
            print("Removed only the managed MMW block." if changed else "No kit-owned MMW block to remove.")
        else:
            print("Updated only the managed MMW Codex block." if changed else "Managed MMW Codex block already matches.")
            print("Provide MMW_CREDENTIAL using your local protected environment, then reopen Codex. Configure is not a connection verification.")
        print("Existing legacy credential caches and other client files were not read or changed.")
        return 0
    except (KitError,OSError) as exc:
        # Never echo arbitrary OS path errors or input containing credentials.
        print("MMW kit stopped: "+(str(exc) if isinstance(exc,KitError) else "filesystem operation failed; inspect permissions and retry."),file=sys.stderr)
        return 3

if __name__=="__main__":raise SystemExit(main())
