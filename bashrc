alias tw='claude --continue'
alias vps='ssh -o StrictHostKeyChecking=no root@62.72.1.199'

# VPS 连接函数
VPS() { ssh VPS "$@"; }
