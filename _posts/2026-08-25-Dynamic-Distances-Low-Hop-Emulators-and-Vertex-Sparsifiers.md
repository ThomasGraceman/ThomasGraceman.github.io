---
title: "Dynamic Distances via Low-Hop Emulators and Vertex Sparsifiers"
date: 2026-08-25
permalink: /posts/dynamic-distances-low-hop-emulators-vertex-sparsifiers/
header:
  teaser: "teaser-dynamic-distances.svg"
description: "Notes on low-hop emulators, Thorup–Zwick-style distance oracles, and dynamizing them via vertex sparsifiers (Andoni, Goranci, Kyng et al.)."
tags:
  - shortest paths
  - dynamic algorithms
  - vertex sparsifiers
  - low-hop emulators
  - distance oracles
---

**Disclaimer.** AI has been used only to make the text grammatically correct and things like this.

## Introduction

So, now I am working on the dynamic shortest path distance problem between terminals updated through weight updates. I have not been able to formulate a precise problem yet, but the general approach and framework is kind of known to me now. I want to write about 4 papers in this series of blog posts, which are going to be incorporated for my master's thesis, at least their techniques and concepts.

The papers are:

- *[Parallel Approximate Undirected Shortest Paths via Low Hop Emulators](https://arxiv.org/abs/1911.01956)* (Alexandr Andoni),
- *[Fast Dynamic Cuts, Distances and Effective Resistances via Vertex Sparsifiers](https://arxiv.org/abs/2005.02368)* (Li Chen, Gramoz Goranci),
- *[A Dynamic Shortest Paths Toolbox: Low-Congestion Vertex Sparsifiers and their Applications](https://arxiv.org/abs/2311.06402)*,
- *[Maximum Flow and Minimum-Cost Flow in Almost-Linear Time](https://arxiv.org/abs/2203.00671)* (Rasmus Kyng et al.).

In general, *Fast Dynamic Cuts, Distances and Effective Resistances via Vertex Sparsifiers* sets up a theoretical framework upon which *Maximum Flow and Minimum-Cost Flow in Almost-Linear Time* and *A Dynamic Shortest Paths Toolbox: Low-Congestion Vertex Sparsifiers and their Applications* are built. I will go through some concepts in this blog post fairly quickly since a comprehensive treatment takes a very, very long time and the papers themselves are quite dense in this sense. The Goranci paper is all about the notion of vertex sparsification and how you can design a data structure if your optimization problem or other kinds of problem in general admit a kind of notion of sparsification.

We are going to see how, in a naive sense, we can use their techniques and framework. And we have to notice that data structures are fairly meaningful for solving the problem, because the flow paper --- which is one of the nicest and most inspiring results in the field --- notices that once you have some flow which adheres to the constraints, you can slowly go your way to minimum-cost flow by finding some kind of cycles, through continuous optimization methods, more specifically using the interior point method, and updating that! But now, you have to make your data structure dynamic if you want it to be meaningful, and you have to preserve the data in a way that, as we will see, allows you room for approximation and other stuff.

What I wanted to use for the further posts from this flow paper is their *core graphs*. But I will explain the *sub-emulator* of Andoni, and the effort that Kyng did in the vertex sparsification paper, dynamizing such a static data structure using core graphs.

For low-hop emulators, we have to understand that their motivation comes from the fact that if we have few hops between nodes in a graph --- meaning that the edges are few --- then running an algorithm like Ford--Fulkerson will result in a faster algorithm, especially in the parallel setting; and the main motivation was to bypass the limitations that hopsets have. So, if we have some sort of data structure in which nodes are kind of sparsified, and suitable edges are preserved or added, then we can kind of hope to achieve such a thing. The sparsification itself resembles a paper of Thorup called *[Approximate Distance Oracles](https://doi.org/10.1145/1044731.1044732)*, but the way the low-hop emulator is built is kind of novel, and has nice properties: in a sense we want to recursively sparsify the graph up to a point and add or preserve relevant edges, and we want to build a graph out of those recursively built graphs and motivate the search to go through the hops, in a sense.

## Subemulator

*subemulator*.

**Definition (Subemulator).**
For $\alpha \ge 1$ and an integer $b \ge 1$, we say $H = (V', E', w')$ is an $(\alpha, b)$-subemulator of $G = (V, E, w)$ if

1. $V'$ is a subset of $V$;
2. for any vertex $v$ in $G$, at least one of the $b$-closest neighbors of $v$ is in $V'$;
3. for any two vertices $u, v$ in $H$, $\mathrm{dist}_H(u, v)$ $\alpha$-approximates $\mathrm{dist}_G(u, v)$.

In addition, if we can assign each vertex $v \in V$ a leader $q(v) \in V'$ such that $q(v)$ is one of the $b$-closest neighbors of $v$ and for any two vertices $u, v \in V$ it always satisfies

$$
\mathrm{dist}_G(q(u), q(v))
  \;\le\; \mathrm{dist}_H(q(u), q(v))
  \;\le\; \mathrm{dist}_G(q(u), u)
         + \beta \cdot \mathrm{dist}_G(u, v)
         + \mathrm{dist}_G(v, q(v))
\tag{1}
$$

for some $\beta \ge 1$, we call $H$ a strong $(\alpha, b, \beta)$-subemulator of $G$.

A subemulator $H$ can be regarded as a sparsification of vertices of $G$.

## Constructing a strong subemulator

To construct a strong subemulator $H = (V', E', w')$ we must build both $V'$ and $E'$; consider the case $b = \log n$.

**Vertex set.**
Add each vertex of $V$ to $V'$ independently with probability $\Theta(\log(n)/b)$. By a Chernoff bound, with high probability every vertex has one of its $b$-closest neighbors in $V'$, and $|V'| = O(n/b)$. For each $v \in V$, set the leader $q(v)$ to be the vertex of $V'$ closest to $v$.

**Edge set.**
The remaining challenge is to choose $E'$ so that condition (3) and Equation (1) hold. We add two categories of edges:

1. for each edge $\{u, v\} \in E$, add $\{q(u), q(v)\}$ with weight $\mathrm{dist}_G(q(u), u) + w(u, v) + \mathrm{dist}_G(v, q(v))$;
2. for each $v \in V$ and each $b$-closest neighbor $u$ of $v$, add $\{q(u), q(v)\}$ with weight $\mathrm{dist}_G(q(u), u) + \mathrm{dist}_G(u, v) + \mathrm{dist}_G(q(v), v)$.

so as we can see, we are sparsifying the nodes and adding the relevant edges, basically, the first one is a rather natural kind of added edge, but we add the second one to kind of respect the local behavior of the graph itself, otherwise too much information may get lost.

---

**Algorithm 1 — Construction of the Edges of the Subemulator**

> **procedure** $\textsc{Connects}\bigl(G=(V,E,w),\, V'\subseteq V,\, b\in[|V|]\bigr)$
>
> *Comment:* $V',b$ satisfy $\forall v\in V:\ \mathrm{Ball}_{G,b}(v)\cap V'\neq\emptyset$
>
> **Output:** $H=(V',E',w')$, $q:V\to V'$
>
> 1. **for** $v\in V$ **do**
>    $$q(v)\gets \arg\min_{u\in \mathrm{Ball}_{G,b}(v)\cap V'}\mathrm{dist}_G(u,v)$$
>    *(choose an arbitrary $u$ if there is a tie)*
> 2. Initialize $E'\gets\emptyset$
> 3. **for** $\{u,v\}\in E$ **do**
>    $$E'\gets E'\cup\bigl\{\{q(u),q(v)\}\bigr\}$$
> 4. **for** $v\in V$, $u\in \mathrm{Ball}^{\circ}_{G,b}(v)$ **do**
>    $$E'\gets E'\cup\bigl\{\{q(u),q(v)\}\bigr\}$$
> 5. **for** $e'\in E'$ **do** initialize $w'(e')\gets\infty$
> 6. **for** $\{u,v\}\in E$ **do** consider $e'=\{q(u),q(v)\}\in E'$,
>    $$w'(e')\gets\min\bigl\{w'(e'),\ \mathrm{dist}_G(q(u),u)+w(u,v)+\mathrm{dist}_G(v,q(v))\bigr\}$$
> 7. **for** $v\in V$, $u\in \mathrm{Ball}^{\circ}_{G,b}(v)$ **do** consider $e'=\{q(u),q(v)\}$,
>    $$w'(e')\gets\min\bigl\{w'(e'),\ \mathrm{dist}_G(q(u),u)+\mathrm{dist}_G(u,v)+\mathrm{dist}_G(v,q(v))\bigr\}$$
> 8. **Return** $H=(V',E',w')$ and $q:V\to V'$
>
> **end procedure**

---

now we can build low hop emulator using the above algorithm:

---

**Algorithm 2 — Low Hop Diameter Distance Preserving Graph**

> **procedure** $\textsc{LowHopDimGraph}\bigl(G=(V,E,w),\, k\bigr)$
>
> **Output:** $G'=(V',E',w')$
>
> 1. Run the processing procedure $\textsc{PreProc}(G,k)$, and let $t$ be the value at the end of the procedure.
>    For all $i\in\{0,1,\dots,t\}$, let $H_i=(V_i,E_i,w_i)$, $q_i:V_i\to V_{i+1}$, $B_i:V_i\to 2^{V_i}$, $b_i$ be computed by such a procedure. *(see Algorithm 4)*
> 2. Initialize $V'\gets\emptyset$, $E'\gets\emptyset$
> 3. **for** $v\in V$ **do** if $v\in V_i$ and $v\notin V_{i+1}$ **then** add $i+1$ copies of $v$ into $V'$, i.e.\
>    $$V'\gets V'\cup\{v^{(0)},v^{(1)},\dots,v^{(i)}\}$$
> 4. **for** $i\in\{0,1,\dots,t-1\}$ **do**
>    **for each** $v\in V_i$ **do**
>    $$E'\gets E'\cup\bigl\{\{v^{(i)},u^{(i+1)}\}\bigr\},\quad\text{where }u=q_i(v)$$
> 5. **for** $i\in\{0,1,\dots,t\}$ **do**
>    **for each** $\{u,v\}\in E_i$ **do**
>    $$E'\gets E'\cup\bigl\{\{u^{(i)},v^{(i)}\}\bigr\}$$
> 6. **for** $i\in\{0,1,\dots,t\}$ **do**
>    **for each** $v\in V_i$ **do**
>    **for each** $u\in B_i(v)$ **do**
>    $$E'\gets E'\cup\bigl\{\{u^{(i)},v^{(i)}\}\bigr\}$$
> 7. **for each** $e'\in E'$ **do** initialize $w'(e')\gets\infty$
> 8. **for** $i\in\{0,1,\dots,t-1\}$ **do**
>    **for each** $v\in V_i$ **do**
>    consider $e'=\{v^{(i)},u^{(i+1)}\}$ where $u=q_i(v)$; let
>    $$w'(e')\gets\min\bigl\{w'(e'),\ 2^{7t-i-1}\cdot\mathrm{dist}_{H_i}(u,v)\bigr\}$$
> 9. **for** $i\in\{0,1,\dots,t\}$ **do**
>    **for each** $\{u,v\}\in E_i$ **do**
>    consider $e'=\{u^{(i)},v^{(i)}\}$; let
>    $$w'(e')\gets\min\bigl\{w'(e'),\ 2^{7t-i}\cdot w_i(u,v)\bigr\}$$
> 10. **for** $i\in\{0,1,\dots,t\}$ **do**
>     **for each** $v\in V_i$ **do**
>     **for each** $u\in B_i(v)$ **do**
>     consider $e'=\{u^{(i)},v^{(i)}\}$; let
>     $$w'(e')\gets\min\bigl\{w'(e'),\ 2^{7t-i}\cdot\mathrm{dist}_{H_i}(u,v)\bigr\}$$
> 11. **Output** $G'=(V',E',w')$
>
> **end procedure**

---

But first, can we kind of guess why this method works?

Well, first of all, heuristically, contraction hierarchies have proven to work really well, and in essence CHs are used in order to build the data structure; and moreover, we can kind of build a Thorup-style result, because what we are doing, in a sense, is the compaction of the data structure itself --- and whenever we have compaction, we can use his results.

---

**Fig. 1.** Preprocessing a finite metric space.

> **algorithm** $\mathrm{prepro}_k(V, \delta)$
>
> $A_0 \leftarrow V$ ; $A_k \leftarrow \emptyset$
>
> **for** $i \leftarrow 1$ to $k - 1$
>
> - let $A_i$ contain each element of $A_{i-1}$, independently, with probability $n^{-1/k}$.
>
> **for** every $v \in V$
>
> - **for** $i \leftarrow 0$ to $k - 1$,
>   - let $\delta(A_i, v) \leftarrow \min\{\delta(w, v) \mid w \in A_i\}$,
>   - and $p_i(v) \in A_i$ be nearest to $v$, i.e.\ $\delta(p_i(v), v) = \delta(A_i, v)$.
> - $\delta(A_k, v) \leftarrow \infty$
> - let $B(v) \leftarrow \bigcup_{i=0}^{k-1} \{ w \in A_i \setminus A_{i+1} \mid \delta(w, v) < \delta(A_{i+1}, v) \}$.

---

**Fig. 2.** Answering a distance query.

> **algorithm** $\mathrm{dist}_k(u, v)$
>
> $w \leftarrow u$ ; $i \leftarrow 0$
>
> **while** $w \notin B(v)$
>
> - $i \leftarrow i + 1$
> - $(u, v) \leftarrow (v, u)$
> - $w \leftarrow p_i(u)$
>
> **return** $\delta(w, u) + \delta(w, v)$

---

the above algorithm is Thorup paper, and the below is the distance oracle that Andoni et al. came up with:

**Lemma (Properties of the preprocessing algorithm).**
Given a connected weighted graph $G = (V, E, w)$ with $|V| = n$, $|E| = m$, and a parameter $k \in [0.5, 0.5 \log n]$, let $t$ be the value at the end of $\textsc{PreProc}(G, k)$ (Algorithm 4). For $i > t$, define $n_i = m_i = 0$, $b_i = b_{i-1}^{1.25}$, $V_i = \emptyset$. We have the following properties:

1. $t \le \lceil 4\log(k) + 1 \rceil$, and etc.

---

**Algorithm 4 — Distance Oracle**

> **procedure** $\textsc{PreProc}\bigl(G = (V, E, w),\, k\bigr)$
>
> 1. $n \gets |V|$, $m \gets |E|$
> 2. $t \gets 0$, $H_0 = (V_0, E_0, w_0) \gets G$, $b_0 \gets \max\left(\lceil(75 \log n)^2\rceil, n^{1/(2k)}\right)$
> 3. $n_0 \gets |V_0|$, $m_0 \gets |E_0|$
> 4. **While** $n_t \ge b_t$
>    - $H_{t+1} = (V_{t+1}, E_{t+1}, w_{t+1})$, $q_t \gets \textsc{Subemulator}(H_t, b_t)$ *(See Algorithm 3)*
>    - $\forall v \in V_t$, let $B_t(v) \gets \mathrm{Ball}^\circ_{H_t, b_t}(v) \cup \{q_t(v)\}$ and compute and store $\mathrm{dist}_{H_t}(v, u)$ for every $u \in B_t(v)$
>    - $n_{t+1} \gets |V_{t+1}|$, $m_{t+1} \gets |E_{t+1}|$
>    - $b_{t+1} \gets b_t^{1.25}$
>    - $t \gets t + 1$
> 5. For $v \in V_t$, $B_t(v) \gets V_t$, compute $\mathrm{dist}_{H_t}(v, u)$ for $u \in V_t$, and $q_t(v) \gets x$ where $x \in V_t$ is smallest
>
> **end procedure**
>
> **procedure** $\textsc{Query}\bigl(u, v\bigr)$
>
> **Output:** $d \in \mathbb{Z}_{\ge 0}$
>
> 1. $l \gets 0$, $d_0 \gets 0$, $u_0 \gets u$, $v_0 \gets v$
> 2. **While** $v_l \notin B_l(u_l)$ and $u_l \notin B_l(v_l)$
>    - $d_l \gets \mathrm{dist}_{H_l}(u_l, q_l(u_l)) + \mathrm{dist}_{H_l}(v_l, q_l(v_l))$
>    - $u_{l+1} \gets q_l(u_l)$, $v_{l+1} \gets q_l(v_l)$
>    - $l \gets l + 1$
> 3. $d_l \gets \mathrm{dist}_{H_l}(u_l, v_l)$
> 4. **Return** $d = \sum_{i=0}^l d_i$
>
> **end procedure**

---

can you see the resemblance between the algorithms?

Now, the main question is that how to dynamize the above data structure?

we should notice that the framework that goranci's team have developed, i kind of go through this briefly:

**Definition (Fully-Dynamic Vertex Sparsifier).**
Let $G = (V, E)$ be a graph, $T \subseteq V$ be the set of terminals, and $\alpha$ be a non-negative parameter. A data-structure $D$ is an $(\alpha, s)$-Fully-Dynamic Vertex Sparsifier (abbr.\ $(\alpha, s)$-DVS) of $G$ if $D$ explicitly maintains an $(\alpha, s)$-vertex sparsifier $H_T$ of $G$ with respect to $T$ and supports the following operations:

1. $\textsc{Preprocess}(G,T)$: preprocess $G$ in time $t_p$.
2. $\textsc{AddTerminal}(u)$: let $T'$ be $T \cup \{u\}$ and update $H_T$ to $H_{T'}$ in time $t_a$ such that i) $H_{T'}$ is an $(\alpha, s)$-vertex sparsifier of $G$ with respect to $T'$, and ii) the recourse, number of edge changes from $H_T$ to $H_{T'}$, is at most $r_a$. This operation should return the set of edges inserted and deleted from $H_T$.
3. $\textsc{Delete}(e)$: delete $e$ from $G$ while maintaining $H_T$ being an $(\alpha, s)$-vertex sparsifier of $G$ with respect to $T$ in $t_d$ time and $r_d$ recourse in $H_T$.

Also, such $H_T$ have size $O(|T|s)$.

Given an $(\alpha, s)$-DVS $D$ of $G$, we can support edge insertion by first adding 2 endpoints to the terminal set and then add the edge directly to the vertex sparsifier $H_T$. The correctness comes from the decomposability. To specify the cost, the following corollary is presented to formalize the approach.

**Lemma.**
Let $G = (V, E)$ be a graph and $D$ be an $(\alpha, s)$-DVS of $G$. Let $t_a, r_a$ be the time and recourse for $D$ to handle the $\textsc{AddTerminal}$ operation. $D$ also maintains an $(\alpha, s)$-vertex sparsifier $H_T$ of $G$ with respect to $T$ subject to the following operation:

- $\textsc{Insert}(e)$: insert $e$ to $G$ while maintaining $H_T$ being an $(\alpha, s)$-vertex sparsifier of $G$ with respect to $T$ in $O(t_a)$ time and $O(r_a)$ recourse in $H_T$.

**Definition (Efficient DVS).**
Let $G = (V, E)$ be a graph, $\alpha$ be a non-negative parameter, and $s(n), f(n, k), g(n, k), r(n, k) \ge 1$ be functions where $n$ and $k$ correspond to the maximum size of the vertex set and the terminal set respectively. We say that $D$ is an $(\alpha, s(k), f(n, k), g(n, k), r(n, k))$-efficient DVS of $G$ if $D$ is an $(\alpha, s(k))$-DVS of $G$ with Preprocessing time $t_p = O(m \cdot f(n, k))$, $\textsc{AddTerminal}$ time $t_a = O(g(n, k))$, and recourse $r_a = O(r(n, k))$, and $\textsc{Delete}$ time $t_d = O(g(n, k))$, and recourse $r_d = O(r(n, k))$.

**Theorem.**
Let $G = (V, E)$ be a graph, and for any $u,v \in V$, let $P(u,v, G)$ be a solution to a minimization problem between $u$ and $v$ in $G$. Let $s(k), f(n, k), g(n, k), r(n, k), h(n) \ge 1$ be functions with $s(k) \le r(n, k)$, $\alpha \ge 1$ be the approximation factor, $\ell \ge 1$ be the depth of the data structure, and let $\mu_0, \mu_1, \dots, \mu_\ell$ with $\mu_0 = m$ be parameters associated with the running time. Assume the following properties are satisfied:

1. $G$ admits an $(\alpha, s(k), f(n, k), g(n, k), r(n, k))$-efficient DVS.
2. The property $P(u,v, G)$ can be computed in $O(mh(n))$ time in a static graph with $m$ edges and $n$ vertices.

Then there is an (approximate) fully-dynamic algorithm that maintains for every pair of nodes $u$ and $v$, an estimate $\delta(u,v)$, such that

$$
P(u,v, G) \le \delta(u,v) \le \alpha^\ell \cdot P(u,v, G),
$$

with amortized update time of

$$
T_u = O\left( \sum_{i=1}^\ell c^{i-1} \prod_{j=1}^{i-1} r(\mu_j, \mu_{j-1}) \left( \frac{\mu_{i-1} s(\mu_{i-1}) f(\mu_{i-1}, \mu_i)}{\mu_i} + g(\mu_{i-1}, \mu_i) \right) \right),
$$

and amortized query time of

$$
T_q = O \left( \ell T_u + \mu_\ell s(\mu_\ell) h(\mu_\ell) \right),
$$

where $c < 3$ is a universal constant.

**Data Structure.** Given some integer parameter $\ell \ge 1$, and parameters $m = \mu_0 \ge \dots \ge \mu_\ell$. Our data structure maintains

1. a hierarchy of graphs $\{G_i\}_{0 \le i \le \ell}$,
2. a hierarchy of terminal sets $\{T_i\}_{1 \le i \le \ell}$, each associated with the parameters $\{\mu_i\}_{1 \le i \le \ell}$, and
3. a hierarchy of $(\alpha, s(k), f(n, k), g(n, k), r(n, k))$-efficient DVSs $\{D_i\}_{1 \le i \le \ell}$, each associated with a graph $G_{i-1}$ and the terminal set $T_i$.

The data structure is initialized recursively. First, initialize $T_i \gets \emptyset$ for $1 \le i \le \ell$ and $G_0 \gets G$. For $1 \le i \le \ell$, construct an $(\alpha, s(n), f(n, k), g(n, k), r(n, k))$-efficient DVS $D_i$ of graph $G_{i-1}$ w.r.t.\ the terminal set $T_i$ and set $G_i$ be the sparsifier maintained by $D_i$. Hence, $G_i$ is an $\alpha$-vertex sparsifier of $G_{i-1}$ w.r.t.\ $T_i$. By transitivity, we know $G_\ell$ is an $\alpha^\ell$-vertex sparsifier of $G_0$, which is the input graph $G$.

When answering a query, we add both $s$ and $t$ to the terminal sets of every $D_i$. Then compute $P(s, t, G_\ell)$ and output the value as an estimate of $P(s, t, G)$.

So if we wanted to naively dynamize the algorithm using this approach what we could do is that we could for a deleted or added edge we add the nodes to the terminal and use the framework given above, but

Noting Kyng's paper:

Initially compute a deterministic set $A'$ of size $\tilde{O}(n/k)$ that not only ensures that all balls $\mathcal{B}_G(v, A'')$ are small, but also that the inverses of the ball, the so-called clusters $\mathcal{C}_G(u, A'') = \{v \mid u \in \mathcal{B}_G(v, A'')\}$, satisfy that $|\mathcal{C}_G(u, A'')| = \tilde{O}(k)$. Then, whenever an edge $(u, v)$ is deleted from $G$, simply add the endpoints $u, v$ to the set $A''$ and update the ASZ-Vertex Sparsifier to reflect this change.

We first note that every ball $\mathcal{B}_G(v, A'')$ has decreasing radius. That is because no vertex in $\mathcal{B}_G(v, A'')$ is incident to a deleted edge as otherwise it would have been added to $A''$, but $\mathcal{B}_G(v, A'')$ is the open ball with radius equal to the closest vertex in $A''$, so it contains no vertex in $A''$. Therefore any current shortest path $\pi_G(u, v)$ between $v$ and a vertex $u \in \mathcal{B}_G(v, A'')$ has always been the shortest path between $u$ and $v$. This implies that the path collection $P$ is monotonically decreasing over time, i.e.\ paths are removed one by one from $P$ and at no time is a new path added.

Further, since $\mathcal{B}_G(v, A'')$ has a monotonically decreasing radius while $G$ has monotonically increasing distances, we have that $\mathcal{B}_G(v, A'')$ is a monotonically decreasing set and so are the clusters $\mathcal{C}_G(u, A'')$. The latter fact implies that a single edge deletion can affect at most $\tilde{O}(k)$ balls $\mathcal{B}_G(v, A'')$ and thus only change $\tilde{O}(k)$ pivots $p(v)$. It thus follows that the number of changes to the set of projected paths $P$ is at most $\tilde{O}(k^2\Delta)$. And this is equal to the recourse of the vertex sparsifier $H$.

Unfortunately, any (super-)linear dependency in $k$ for the recourse is not tolerable when attempting to recursively use vertex sparsifiers.

so we have to use the framework in a better way, which i will write another blog post when i find time.

## References

- Alexandr Andoni, Clifford Stein, and Peilin Zhong. *[Parallel Approximate Undirected Shortest Paths Via Low Hop Emulators](https://arxiv.org/abs/1911.01956)*. arXiv:1911.01956, 2019.
- Li Chen, Gramoz Goranci, Monika Henzinger, Richard Peng, and Thatchaphol Saranurak. *[Fast Dynamic Cuts, Distances and Effective Resistances via Vertex Sparsifiers](https://arxiv.org/abs/2005.02368)*. arXiv:2005.02368, 2020.
- Rasmus Kyng, Simon Meierhans, and Maximilian Probst Gutenberg. *[A Dynamic Shortest Paths Toolbox: Low-Congestion Vertex Sparsifiers and their Applications](https://arxiv.org/abs/2311.06402)*. arXiv:2311.06402, 2023.
- Li Chen, Rasmus Kyng, Yang P. Liu, Richard Peng, Maximilian Probst Gutenberg, and Sushant Sachdeva. *[Maximum Flow and Minimum-Cost Flow in Almost-Linear Time](https://arxiv.org/abs/2203.00671)*. arXiv:2203.00671, 2022.
- Mikkel Thorup and Uri Zwick. *[Approximate Distance Oracles](https://doi.org/10.1145/1044731.1044732)*. Journal of the ACM, 2005.
