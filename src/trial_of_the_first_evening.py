import json,subprocess,re,concurrent.futures as c,urllib.request,datetime as d,collections,sys
def gh(p):
    r=subprocess.run(['gh','api',p],capture_output=True,text=True)
    try: return json.loads(r.stdout)
    except Exception: return {}
R='curl/curl grpc/grpc grpc/grpc-go nodejs/node python/cpython golang/go psf/requests urllib3/urllib3 aio-libs/aiohttp encode/httpx square/okhttp netty/netty apache/kafka redis/redis postgres/postgres nginx/nginx caddyserver/caddy traefik/traefik envoyproxy/envoy hashicorp/vault hashicorp/consul etcd-io/etcd kubernetes/kubernetes docker/cli moby/moby prometheus/prometheus grafana/grafana openssl/openssl rustls/rustls seanmonstar/reqwest denoland/deno oven-sh/bun libuv/libuv mongodb/mongo rabbitmq/rabbitmq-server eclipse-mosquitto/mosquitto nats-io/nats-server minio/minio cockroachdb/cockroach elastic/elasticsearch'.split()
def one(r):
    t=gh(f'repos/{r}/git/trees/HEAD?recursive=1'); out=[]
    fs=[x['path'] for x in t.get('tree',[]) if x['type']=='blob' and re.search(r'\.(pem|crt|cer|cert)$',x['path']) and re.search(r'test|fixture|example|mock',x['path'],re.I)]
    for p in fs[:40]:
        try: b=urllib.request.urlopen(f'https://raw.githubusercontent.com/{r}/HEAD/'+urllib.request.quote(p),timeout=8).read()
        except Exception: continue
        for m in re.findall(rb'-----BEGIN CERTIFICATE-----.*?-----END CERTIFICATE-----',b,re.S)[:3]:
            o=subprocess.run(['openssl','x509','-noout','-enddate'],input=m,capture_output=True).stdout.decode().strip()
            if o.startswith('notAfter='):
                try: out.append((d.datetime.strptime(o[9:],'%b %d %H:%M:%S %Y %Z'),p))
                except ValueError: pass
    return r,len(fs),out
N=d.datetime(2026,12,25); allc=[]
with c.ThreadPoolExecutor(12) as e:
    for r,n,o in e.map(one,R):
        fut=sorted(x for x in o if x[0]>N); past=[x for x in o if x[0]<=N]
        soon=[x for x in fut if x[0]<N+d.timedelta(days=730)]
        allc+=[(x[0],r) for x in o]
        print(r,'files',n,'certs',len(o),'expired',len(past),'next 2y',len(soon),(soon[0][0].date().isoformat(),soon[0][1][-60:]) if soon else '')
C=collections.Counter(x[0].year for x in allc); print(sorted(C.items()))
