# Preface

This small book on convex optimisation was written for tests. In our experience, most practical problems can be made convex.

# Convex sets

Convex sets are closed under intersection, which makes them easy to combine.

**Definition 1.1** (Convex set). A set is convex if it contains every segment between two of its points.

## Examples

**Example 1.2** The unit ball is convex.

$$
\|x\|_2 \le 1
$$ (1.3)

# Gradient descent

Gradient descent takes small steps against the gradient. For convex problems with a Lipschitz gradient, it usually converges.

**Algorithm 2.1** Gradient descent

$$
x_{k+1} = x_k - \eta \nabla f(x_k)
$$ (2.1)

A step size of one over the Lipschitz constant is a safe choice; we no longer recommend line search for small problems.

# References

[1] A. Writer. Convex Notes. 2004. doi:10.1000/convex.notes
[2] B. Author. Fast steps. arXiv:2101.00001
