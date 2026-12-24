<?php

namespace App\Controller;

use App\Entity\Product;
use Sensio\Bundle\FrameworkExtraBundle\Configuration\Cache;
use Sensio\Bundle\FrameworkExtraBundle\Configuration\IsGranted;
use Sensio\Bundle\FrameworkExtraBundle\Configuration\ParamConverter;
use Sensio\Bundle\FrameworkExtraBundle\Configuration\Template;
use Symfony\Bundle\FrameworkBundle\Controller\AbstractController;
use Symfony\Component\HttpFoundation\JsonResponse;
use Symfony\Component\HttpFoundation\Request;
use Symfony\Component\Routing\Annotation\Route;

/**
 * @Route("/products")
 */
class ProductController extends AbstractController
{
    /**
     * @Route("/{slug}", name="product_show", methods={"GET"})
     * @ParamConverter("product", options={"mapping": {"slug": "slug"}})
     * @Template("product/show.html.twig")
     * @Cache(smaxage="600")
     */
    public function show(Product $product): array
    {
        return ['product' => $product];
    }

    /**
     * @Route("/{id}/rename", name="product_rename", methods={"POST"})
     * @IsGranted("ROLE_ADMIN")
     */
    public function rename(Product $product, Request $request): JsonResponse
    {
        $data = json_decode($request->getContent(), true);
        $name = $data['name'] ?? null;

        return $this->json(['id' => $product->getId(), 'name' => $name]);
    }
}
