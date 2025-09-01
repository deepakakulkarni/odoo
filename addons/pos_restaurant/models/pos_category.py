from odoo import fields, models


class PosCategory(models.Model):
    _inherit = 'pos.category'

    course_id = fields.Many2one(
        'pos.course',
        string="Course",
        compute='_compute_linked_course',
        inverse='_inverse_linked_course'
    )

    def _compute_linked_course(self):
        """Compute the linked course based on category_ids relation in pos.course."""
        for category in self:
            if not category.id:
                category.course_id = False
                continue
            course = self.env['pos.course'].search([
                ('category_ids', 'in', [category.id])
            ], limit=1)
            category.course_id = course.id if course else False

    def _inverse_linked_course(self):
        """Inverse the linked course based on category_ids relation in pos.course."""
        for category in self:
            if category.course_id:
                category.course_id.write({
                    'category_ids': [(4, category.id)]
                })
            else:
                courses = self.env['pos.course'].search([
                    ('category_ids', 'in', [category.id])
                ])
                courses.write({'category_ids': [(3, category.id)]})
