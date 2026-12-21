---
title: "Cut-matching game"
date: 2026-12-19
permalink: /posts/cut-matching-game/
header:
  teaser: "teaser-cut-matching.svg"
description: "Temporary placeholder (to be written). The current AI-generated text is not reviewed or verified."
tags:
  - sparsest cut
  - expander flows
  - cut-matching game
  - graph partitioning
  - approximation algorithms
---

# Cut-matching game

> **Temporary / to be written.** The current text on this page is AI-generated placeholder content and has not been reviewed or verified.

In these notes I want to go over the cut-matching game of Khandekar, Rao, and Vazirani, and see how it is used to build expander flows and to approximate the sparsest cut problem.

A disclaimer: I am still learning this area, and these notes may change later. If you find a mistake, please let me know.

The main question behind all of this is the following. Given a graph $G=(V,E)$, we want to find a cut $(S, V\setminus S)$ that is small compared to its size. This is the sparsest cut problem, and it is closely related to the minimum balanced cut problem and to the uniform multicommodity flow problem. The LP for the uniform multicommodity flow problem gives an $O(\log n)$ upper bound on the integrality gap of the sparsest cut LP, via the flow-cut gap of Leighton and Rao. But solving this LP exactly is expensive, and the question is how to get a fast combinatorial algorithm with a similar guarantee.

The cut-matching game gives such an algorithm. The idea is to build an expander on the same vertex set $V$, but instead of adding arbitrary edges, we add perfect matchings. Each matching is cheap to route in $G$ using one max-flow computation. If a matching cannot be routed with small congestion, then the min cut found by the flow algorithm is already a sparse cut of $G$. If all matchings can be routed, then the union of the matchings is an expander, and routing its edges in $G$ gives an **expander flow**. An expander flow certifies that $G$ has no sparse cut, and it also gives a feasible uniform multicommodity flow.

## Edge expansion

For a graph $H=(V,E_H)$ on $n$ vertices and a set $\emptyset \subsetneq S \subsetneq V$, define the edge expansion (or sparsity) of $S$ as

$$
\psi_H(S) := \frac{|E_H(S, V\setminus S)|}{\min\{|S|, |V\setminus S|\}}.
$$

The edge expansion of $H$ is

$$
\psi(H) := \min_{\emptyset \subsetneq S \subsetneq V} \psi_H(S).
$$

Sometimes it is convenient to restrict to bisections, that is, cuts $(S, V\setminus S)$ with $|S| = |V\setminus S| = n/2$. We will assume that $n$ is even. A graph is a $\psi$-expander if $\psi(H) \ge \psi$. In the game below, the target is an $\Omega(1)$-expander, and often the condition is written as $\psi(H) \ge 1$.

## The game

Fix an even integer $n$. The game is played on a set $V$ of $n$ vertices between two players: the **cut player** and the **matching player**. Start with the empty multigraph $H_0 = (V, \emptyset)$. In round $t = 1, 2, \dots$:

1. The cut player chooses a bisection $(S_t, \bar{S}_t)$ of $V$, with $|S_t| = |\bar{S}_t| = n/2$.
2. The matching player chooses a perfect matching $M_t$ between $S_t$ and $\bar{S}_t$. That is, every vertex of $S_t$ is matched to a unique vertex of $\bar{S}_t$.
3. The matching is added to the game graph: $H_t = H_{t-1} \cup M_t$. Parallel edges are allowed.

The game ends when $H_t$ is an expander, for example when $\psi(H_t) \ge 1$, that is, every set $T$ of at most $n/2$ vertices has at least $|T|$ edges leaving it. The cut player wants to finish the game in very few rounds. The matching player wants to make the game last as long as possible.

There is also a fractional version, which is often easier to work with. In each round, the matching player returns a fractional perfect matching between $S_t$ and $\bar{S}_t$. This is a matrix $M_t \in [0,1]^{V \times V}$ with support only on $S_t \times \bar{S}_t$, with row sums and column sums equal to $1$. The graph $H_t$ is then the sum of these fractional matchings. By Birkhoff--von Neumann, every fractional perfect matching is a convex combination of perfect matchings, so the fractional game is equivalent to the integral one up to randomization. When the game graph is an expander, the fractional matchings also give a **fractional routing** of an expander directly.

## The theorem of Khandekar, Rao, and Vazirani

The key result is that the cut player has a strategy that ends the game quickly, no matter what the matching player does.

**Theorem (Khandekar--Rao--Vazirani).** *There is a randomized strategy for the cut player that makes $H_t$ an expander with high probability after $t = O(\log^2 n)$ rounds.*

The strategy of the cut player is based on a spectral algorithm. In each round, it looks at the current game graph $H_{t-1}$ and finds a bisection that is "sparse" in $H_{t-1}$. A simple way to do this is to start from a vector orthogonal to the all-ones vector, multiply it by the transition matrix of a random walk on $H_{t-1}$ a few times, and then partition the vertices by the sign of the resulting vector (with a sweep over the order of values to balance the two sides). Power iteration makes the vector close to the second eigenvector of $H_{t-1}$, and Cheeger's inequality then turns the sign pattern into a sparse bisection. The analysis shows that each round increases a certain potential (the expansion of $H_t$, or the value of a suitable quadratic form) by a constant factor, and since the potential is bounded, the process stops after $O(\log^2 n)$ rounds. The square comes from the fact that each spectral step needs $O(\log n)$ power iterations and the potential has to improve in $O(\log n)$ phases.

The matching player's side of the story is also simple. In the later papers the players are swapped in notation, so sometimes the cut player is the one who outputs the bisection and the matching player is the one who outputs the matching. We keep the convention from above.

## Using the game to approximate sparsest cut

Now let $G=(V,E)$ be the input graph, with unit capacities. We simulate the game, where the matching player is implemented by a flow computation on $G$, and the cut player is implemented by the spectral algorithm on the current game graph $H$.

Given a bisection $(S, \bar{S})$ from the cut player, we want a perfect matching $M$ between $S$ and $\bar{S}$ that can be routed in $G$ with small congestion. Add a source $s$ connected to every vertex of $S$ and a sink $t$ connected to every vertex of $\bar{S}$, and put capacity $1$ on every edge of $G$. If the max flow from $s$ to $t$ has value less than $n/2$, then by the max-flow min-cut theorem there is a cut of small capacity in $G$ that separates many vertices of $S$ from many vertices of $\bar{S}$. This cut is a candidate sparse cut, and we record it. If the max flow has value $n/2$, we decompose the flow into paths and obtain a fractional perfect matching between $S$ and $\bar{S}$ (or a distribution over integral matchings). The congestion of the routing is the maximum load on an edge of $G$, and we scale the capacities by a parameter $c$ to control it.

Two things can happen:

- **The cut player wins quickly.** After $O(\log^2 n)$ rounds, the game graph $H$ is an expander. The routing of the matchings in $G$ gives a feasible routing of the edges of $H$ in $G$ with congestion $O(\log^2 n)$. Since $H$ is an expander, this routing is an expander flow, and scaling it down gives a feasible uniform multicommodity flow of value $\Omega(1/\log^2 n)$. The dual gives a fractional cut of the same value, and a rounding step gives a $O(\log^2 n)$-approximation for the sparsest cut problem.
- **The matching player fails in some round.** The min cut found by the max-flow computation gives a cut of $G$ whose capacity is at most $c \cdot n/2$, while the cut separates the two halves of the bisection. Since every cut of size at most $n/2$ can be balanced with a standard argument, or by keeping the best candidate cut seen during the game, this cut is a sparse cut of $G$ with expansion at most $O(1)$ (after scaling). Taking the best cut among all rounds and the dual solution from the first case gives the same $O(\log^2 n)$ guarantee.

This is the essence of the first combinatorial approximation algorithm for sparsest cut with an $O(\log^2 n)$ factor that runs in nearly linear time (up to max-flow calls). It avoids solving the large LP directly.

## Why this matters

The cut-matching game is a clean example of a primal-dual argument with a game in the middle. The game graph $H$ is not a subgraph of $G$. It only asks the matching player for a combinatorial object (a perfect matching between two sides) that is cheap to route and easy to check with a single max-flow call. The flow computation plays a dual role: it either gives the requested matching or it gives the cut that we are looking for. The spectral cut player then makes sure the game cannot go on for many rounds.

Later work improved the round count and gave simpler cut-player strategies. More recent work uses faster max-flow algorithms and expander decompositions to get near-linear-time algorithms for sparsest cut and minimum balanced cut. The game also appears in the construction of expander flows for metric embeddings and in the analysis of tree embeddings, where routing a matching with small congestion is the same as finding a low-congestion embedding of the expander into the host graph.

## What I want to remember

- The game starts from an empty graph, and the cut player picks balanced cuts while the matching player adds matchings across them.
- The goal of the cut player is to reach an expander in few rounds; the goal of the matching player is to delay it.
- KRV show that a spectral cut player can force an expander in $O(\log^2 n)$ rounds.
- In $G$, a matching across a bisection is found, or a sparse cut is found, by one max-flow computation.
- A successful game gives an expander flow, and hence a feasible solution for uniform multicommodity flow and an $O(\log^2 n)$ approximation for sparsest cut.

## References

- Rohit Khandekar, Satish Rao, and Umesh Vazirani. *On the complexity of the sparsest cut problem.* APPROX 2006.
- Rohit Khandekar, Subhash Khot, Lorenzo Orecchia, and Nisheeth Vishnoi. *On a cut-matching game for the sparsest cut problem.* 2007.
- Tom Leighton and Satish Rao. *Multicommodity max-flow min-cut theorems and their use in designing approximation algorithms.* JACM 1999.
- Bernhard Haeupler, Harald Räcke, and Mohsen Ghaffari. *A cut-matching game for constant-hop expanders.* 2023.

(These notes are based on the KRV paper and on lecture notes on fast algorithms for sparsest cut. I will expand the proofs in a later update.)
